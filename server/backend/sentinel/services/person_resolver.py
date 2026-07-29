"""SENTINEL-OSINT 跨源实体消歧服务

将多个 OSINT 工具的输出聚类为统一的人物实体，并写入 Neo4j 图谱。

聚类流程（5 步）：
    Step 1  精确主键分组（email / username）
    Step 2  模糊合并（rapidfuzz 相似度 > 88，邮箱前缀匹配）
    Step 3  人脸交叉验证（CompreFace embed → Milvus cosine < 0.15）
    Step 4  置信度计算（0.3*源数/5 + 0.4*有泄露 + 0.3*有头像，上限 1.0）
    Step 5  写入 Neo4j 图谱（Person + USES_EMAIL/REGISTERED_ON/APPEARS_IN/LEAKED_IN）

所有外部依赖（Neo4j / Milvus / CompreFace）延迟初始化，不可用时优雅降级。
"""
import asyncio
import base64
import logging
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)


# ============================================
# 数据类
# ============================================
@dataclass
class OSINTRecord:
    """单条 OSINT 记录（来自某个工具的结果）"""
    source: str               # spiderfoot, maigret, holehe, leaky, dump_hub, compreface...
    site: str                 # github, linkedin, etc.
    username: str = None
    email: str = None
    realname: str = None
    location: str = None
    avatar_url: str = None
    timestamp: str = None
    extra: dict = field(default_factory=dict)  # 额外字段（泄露密码 hash 等）


@dataclass
class PersonCluster:
    """聚类后的人物实体"""
    person_id: str
    records: List[OSINTRecord] = field(default_factory=list)
    confidence: float = 0.0
    matched_by: List[str] = field(default_factory=list)  # email, username, face...


# ============================================
# PersonResolver 跨源实体消歧
# ============================================
class PersonResolver:
    """跨源实体消歧服务

    接收多个 OSINTRecord，聚类为 PersonCluster，写入 Neo4j 图谱。
    所有外部连接延迟初始化，不可用时跳过对应步骤。
    """

    # 模糊合并阈值
    FUZZ_THRESHOLD = 88
    # Milvus 人脸 cosine 距离阈值（越小越相似）
    FACE_DISTANCE_THRESHOLD = 0.15

    def __init__(
        self,
        neo4j_url: str = "bolt://localhost:7687",
        neo4j_user: str = "neo4j",
        neo4j_pass: str = "osint_pass",
        milvus_host: str = "localhost",
        milvus_port: int = 19530,
        compreface_url: str = "http://localhost:3300",
        compreface_api_key: str = "",
    ):
        self.neo4j_url = neo4j_url
        self.neo4j_user = neo4j_user
        self.neo4j_pass = neo4j_pass
        self.milvus_host = milvus_host
        self.milvus_port = milvus_port
        self.compreface_url = compreface_url.rstrip("/")
        self.compreface_api_key = compreface_api_key

        # 延迟初始化标志
        self._neo4j_driver = None
        self._milvus_collection = None
        self._neo4j_tried = False
        self._milvus_tried = False
        self.neo4j_available = False
        self.milvus_available = False
        self.compreface_available = False
        # CompreFace 可用性在首次调用 _get_face_embed 时探测

    # ============================================
    # 延迟连接
    # ============================================
    def _connect_neo4j(self):
        """延迟连接 Neo4j（失败降级）"""
        if self._neo4j_tried:
            return
        self._neo4j_tried = True
        try:
            from neo4j import GraphDatabase
            self._neo4j_driver = GraphDatabase.driver(
                self.neo4j_url,
                auth=(self.neo4j_user, self.neo4j_pass),
            )
            # 验证连接
            self._neo4j_driver.verify_connectivity()
            self.neo4j_available = True
            logger.info("Neo4j 连接成功，图谱写入已启用")
        except Exception as e:
            logger.warning(f"Neo4j 不可用，跳过图谱写入: {e}")
            self.neo4j_available = False
            self._neo4j_driver = None

    def _connect_milvus(self):
        """延迟连接 Milvus（失败降级）"""
        if self._milvus_tried:
            return
        self._milvus_tried = True
        try:
            from pymilvus import connections, Collection, utility
            connections.connect(
                alias="sentinel",
                host=self.milvus_host,
                port=str(self.milvus_port),
            )
            collection_name = "face_embeddings"
            if utility.has_collection(collection_name, using="sentinel"):
                self._milvus_collection = Collection(
                    collection_name, using="sentinel"
                )
                self._milvus_collection.load()
                self.milvus_available = True
                logger.info("Milvus 连接成功，人脸搜索已启用")
            else:
                logger.warning(f"Milvus 集合 {collection_name} 不存在，跳过人脸搜索")
                self.milvus_available = False
        except Exception as e:
            logger.warning(f"Milvus 不可用，跳过人脸搜索: {e}")
            self.milvus_available = False
            self._milvus_collection = None

    # ============================================
    # CompreFace 人脸嵌入
    # ============================================
    async def _get_face_embed(self, image_url_or_path: str) -> Optional[List[float]]:
        """调用 CompreFace REST API 获取人脸嵌入向量

        支持本地文件路径或 HTTP URL。失败返回 None。
        """
        if not self.compreface_api_key:
            logger.debug("CompreFace API Key 未配置，跳过人脸嵌入")
            return None

        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
                # 判断是本地路径还是 URL
                if image_url_or_path.startswith(("http://", "https://")):
                    # URL: 下载图片后上传
                    img_resp = await client.get(image_url_or_path)
                    if img_resp.status_code != 200:
                        return None
                    img_bytes = img_resp.content
                    files = {"file": ("image.jpg", img_bytes, "image/jpeg")}
                else:
                    # 本地文件
                    p = Path(image_url_or_path)
                    if not p.exists():
                        return None
                    img_bytes = p.read_bytes()
                    files = {"file": (p.name, img_bytes, "image/jpeg")}

                resp = await client.post(
                    f"{self.compreface_url}/api/v1/recognition?det_prob_threshold=0.8",
                    headers={"x-api-key": self.compreface_api_key},
                    files=files,
                )
                if resp.status_code != 200:
                    logger.warning(f"CompreFace 返回 {resp.status_code}")
                    self.compreface_available = False
                    return None
                self.compreface_available = True
                data = resp.json()
                # CompreFace recognition 返回 result[0].subjects[0].similarity
                # embed 接口需要用 /api/v1/faces，这里用 recognition 做近似
                faces = data.get("result", [])
                if not faces:
                    return None
                # 取第一个人脸的嵌入（CompreFace 不直接返回 embed，用 subject 做近似匹配）
                subjects = faces[0].get("subjects", [])
                if subjects:
                    # 返回相似度信息供 Milvus 搜索使用
                    return {
                        "matched_subject": subjects[0].get("subject"),
                        "similarity": subjects[0].get("similarity", 0.0),
                    }
                return None
        except Exception as e:
            logger.warning(f"CompreFace 人脸嵌入失败: {e}")
            self.compreface_available = False
            return None

    async def _milvus_search(self, embed: Any, top_k: int = 5) -> List[dict]:
        """Milvus 人脸向量搜索

        搜索相似人脸，返回 top_k 结果。embed 应为浮点向量。
        """
        if not self.milvus_available:
            return []
        if not isinstance(embed, list):
            return []
        try:
            from pymilvus import connections
            # 确保连接
            self._connect_milvus()
            if self._milvus_collection is None:
                return []

            def _search():
                search_params = {"metric_type": "L2", "params": {"nprobe": 10}}
                results = self._milvus_collection.search(
                    data=[embed],
                    anns_field="embedding",
                    param=search_params,
                    limit=top_k,
                    output_fields=["person_id", "source"],
                )
                out = []
                for hit in results[0]:
                    entity = hit.entity
                    out.append({
                        "person_id": entity.get("person_id", ""),
                        "source": entity.get("source", ""),
                        "distance": hit.distance,
                        "score": hit.score,
                    })
                return out

            return await asyncio.to_thread(_search)
        except Exception as e:
            logger.warning(f"Milvus 搜索失败: {e}")
            return []

    # ============================================
    # 主方法
    # ============================================
    async def resolve(self, records: List[OSINTRecord]) -> List[PersonCluster]:
        """主方法：聚类多条 OSINTRecord 为 PersonCluster

        执行 5 步流程，外部依赖不可用时跳过对应步骤。
        """
        if not records:
            return []

        # Step 1: 精确主键分组
        clusters = self._step1_exact_grouping(records)

        # Step 2: 模糊合并
        clusters = self._step2_fuzzy_merge(clusters)

        # Step 3: 人脸交叉验证
        clusters = await self._step3_face_verify(clusters)

        # Step 4: 置信度计算
        for c in clusters:
            c.confidence = self._compute_confidence(c)

        # Step 5: 写入 Neo4j
        await self._write_neo4j(clusters)

        return clusters

    # ============================================
    # Step 1: 精确主键分组
    # ============================================
    def _step1_exact_grouping(self, records: List[OSINTRecord]) -> List[PersonCluster]:
        """按 email / username 精确分组"""
        clusters: List[PersonCluster] = []
        # key -> cluster index
        email_map: Dict[str, int] = {}
        username_map: Dict[str, int] = {}

        for rec in records:
            placed = False
            # 先按 email 匹配
            if rec.email:
                key = rec.email.lower().strip()
                if key in email_map:
                    clusters[email_map[key]].records.append(rec)
                    placed = True
            # 再按 username 匹配
            if not placed and rec.username:
                key = rec.username.lower().strip()
                if key in username_map:
                    clusters[username_map[key]].records.append(rec)
                    placed = True
            # 新建 cluster
            if not placed:
                pid = f"person_{uuid.uuid4().hex[:12]}"
                cluster = PersonCluster(person_id=pid, records=[rec])
                idx = len(clusters)
                clusters.append(cluster)
                if rec.email:
                    email_map[rec.email.lower().strip()] = idx
                if rec.username:
                    username_map[rec.username.lower().strip()] = idx
                # 记录匹配方式
                if rec.email:
                    cluster.matched_by.append("email")
                if rec.username:
                    cluster.matched_by.append("username")

        logger.info(f"Step1 精确分组: {len(records)} 条记录 -> {len(clusters)} 个簇")
        return clusters

    # ============================================
    # Step 2: 模糊合并
    # ============================================
    def _step2_fuzzy_merge(self, clusters: List[PersonCluster]) -> List[PersonCluster]:
        """使用 rapidfuzz 模糊合并相似簇"""
        if len(clusters) <= 1:
            return clusters
        try:
            from rapidfuzz import fuzz
        except ImportError:
            logger.warning("rapidfuzz 未安装，跳过模糊合并")
            return clusters

        changed = True
        while changed:
            changed = False
            for i in range(len(clusters)):
                if clusters[i] is None:
                    continue
                for j in range(i + 1, len(clusters)):
                    if clusters[j] is None:
                        continue
                    if self._should_merge(clusters[i], clusters[j], fuzz):
                        # 合并 j 到 i
                        clusters[i].records.extend(clusters[j].records)
                        clusters[j] = None
                        changed = True
            # 清理 None
            clusters = [c for c in clusters if c is not None]

        logger.info(f"Step2 模糊合并: -> {len(clusters)} 个簇")
        return clusters

    def _should_merge(self, a: PersonCluster, b: PersonCluster, fuzz) -> bool:
        """判断两个簇是否应该合并"""
        # 邮箱前缀匹配（相同前缀不同域名）
        a_emails = [r.email.lower() for r in a.records if r.email]
        b_emails = [r.email.lower() for r in b.records if r.email]
        for ea in a_emails:
            for eb in b_emails:
                if ea == eb:
                    return True
                # 提取前缀比较
                prefix_a = ea.split("@")[0]
                prefix_b = eb.split("@")[0]
                if prefix_a == prefix_b:
                    if "email_prefix" not in a.matched_by:
                        a.matched_by.append("email_prefix")
                    return True
                # rapidfuzz 模糊匹配
                if fuzz.ratio(prefix_a, prefix_b) > self.FUZZ_THRESHOLD:
                    if "fuzzy_email" not in a.matched_by:
                        a.matched_by.append("fuzzy_email")
                    return True

        # username 模糊匹配
        a_users = [r.username.lower() for r in a.records if r.username]
        b_users = [r.username.lower() for r in b.records if r.username]
        for ua in a_users:
            for ub in b_users:
                if ua == ub:
                    return True
                if fuzz.ratio(ua, ub) > self.FUZZ_THRESHOLD:
                    if "fuzzy_username" not in a.matched_by:
                        a.matched_by.append("fuzzy_username")
                    return True

        # realname 模糊匹配
        a_names = [r.realname.lower() for r in a.records if r.realname]
        b_names = [r.realname.lower() for r in b.records if r.realname]
        for na in a_names:
            for nb in b_names:
                if fuzz.ratio(na, nb) > self.FUZZ_THRESHOLD:
                    if "fuzzy_name" not in a.matched_by:
                        a.matched_by.append("fuzzy_name")
                    return True

        return False

    # ============================================
    # Step 3: 人脸交叉验证
    # ============================================
    async def _step3_face_verify(self, clusters: List[PersonCluster]) -> List[PersonCluster]:
        """人脸交叉验证：CompreFace embed → Milvus 搜索"""
        if not clusters:
            return clusters

        # 检查 CompreFace 是否配置
        if not self.compreface_api_key:
            logger.info("Step3 跳过人脸验证: CompreFace API Key 未配置")
            return clusters

        # 先尝试连接 Milvus
        self._connect_milvus()
        if not self.milvus_available:
            logger.info("Step3 跳过人脸验证: Milvus 不可用")

        merged = set()
        for i, cluster in enumerate(clusters):
            if i in merged:
                continue
            # 找簇中第一个有头像的记录
            avatar = None
            for rec in cluster.records:
                if rec.avatar_url:
                    avatar = rec.avatar_url
                    break
            if not avatar:
                continue
            # 获取人脸嵌入
            embed = await self._get_face_embed(avatar)
            if embed is None:
                continue

            # 如果是 CompreFace recognition 结果（字典形式），直接用匹配的 subject 合并
            if isinstance(embed, dict) and embed.get("matched_subject"):
                matched_subject = embed["matched_subject"]
                similarity = float(embed.get("similarity", 0.0))
                if similarity > (1.0 - self.FACE_DISTANCE_THRESHOLD):
                    # 找到匹配的簇
                    for j, other in enumerate(clusters):
                        if j == i or j in merged:
                            continue
                        if other.person_id == matched_subject:
                            cluster.records.extend(other.records)
                            if "face" not in cluster.matched_by:
                                cluster.matched_by.append("face")
                            merged.add(j)
                            break
                continue

            # 如果是向量形式，用 Milvus 搜索
            if self.milvus_available and isinstance(embed, list):
                results = await self._milvus_search(embed, top_k=5)
                for hit in results:
                    if hit.get("distance", 1.0) < self.FACE_DISTANCE_THRESHOLD:
                        target_pid = hit.get("person_id")
                        for j, other in enumerate(clusters):
                            if j == i or j in merged:
                                continue
                            if other.person_id == target_pid:
                                cluster.records.extend(other.records)
                                if "face" not in cluster.matched_by:
                                    cluster.matched_by.append("face")
                                merged.add(j)
                                break

        # 移除已合并的簇
        result = [c for idx, c in enumerate(clusters) if idx not in merged]
        logger.info(f"Step3 人脸验证: {len(clusters)} -> {len(result)} 个簇")
        return result

    # ============================================
    # Step 4: 置信度计算
    # ============================================
    def _compute_confidence(self, cluster: PersonCluster) -> float:
        """计算置信度

        公式: 0.3*(源数/5) + 0.4*有泄露 + 0.3*有头像，上限 1.0
        """
        sources = set()
        has_leak = False
        has_avatar = False
        for rec in cluster.records:
            sources.add(rec.source)
            if rec.source in ("leaky", "dump_hub"):
                has_leak = True
            if rec.avatar_url:
                has_avatar = True

        source_score = min(len(sources) / 5.0, 1.0)
        leak_score = 1.0 if has_leak else 0.0
        avatar_score = 1.0 if has_avatar else 0.0

        confidence = 0.3 * source_score + 0.4 * leak_score + 0.3 * avatar_score
        return round(min(confidence, 1.0), 4)

    # ============================================
    # Step 5: 写入 Neo4j 图谱
    # ============================================
    async def _write_neo4j(self, clusters: List[PersonCluster]) -> None:
        """写入 Neo4j 图谱

        创建 Person 节点 + USES_EMAIL / REGISTERED_ON / APPEARS_IN / LEAKED_IN 关系。
        不可用时跳过。
        """
        self._connect_neo4j()
        if not self.neo4j_available or self._neo4j_driver is None:
            logger.info("Step5 跳过 Neo4j 写入: 不可用")
            return

        try:
            def _write():
                with self._neo4j_driver.session() as session:
                    for cluster in clusters:
                        # 提取实体信息
                        emails = list({r.email for r in cluster.records if r.email})
                        usernames = list({r.username for r in cluster.records if r.username})
                        sites = list({r.site for r in cluster.records if r.site})
                        leak_sources = list({
                            r.source for r in cluster.records
                            if r.source in ("leaky", "dump_hub")
                        })
                        realname = next(
                            (r.realname for r in cluster.records if r.realname), ""
                        )
                        locations = list({r.location for r in cluster.records if r.location})

                        # 创建 Person 节点
                        session.run(
                            """
                            MERGE (p:Person {person_id: $pid})
                            SET p.realname = $realname,
                                p.confidence = $conf,
                                p.locations = $locs,
                                p.matched_by = $matched
                            """,
                            pid=cluster.person_id,
                            realname=realname,
                            conf=cluster.confidence,
                            locs=locations,
                            matched=cluster.matched_by,
                        )

                        # USES_EMAIL 关系
                        for email in emails:
                            session.run(
                                """
                                MERGE (e:Email {address: $email})
                                MERGE (p)-[:USES_EMAIL]->(e)
                                """,
                                pid=cluster.person_id, email=email,
                            )

                        # REGISTERED_ON 关系
                        for site in sites:
                            session.run(
                                """
                                MERGE (s:Site {name: $site})
                                MERGE (p)-[:REGISTERED_ON]->(s)
                                """,
                                pid=cluster.person_id, site=site,
                            )

                        # APPEARS_IN 关系（username 在某站点出现）
                        for rec in cluster.records:
                            if rec.username and rec.site:
                                session.run(
                                    """
                                    MERGE (s:Site {name: $site})
                                    MERGE (p)-[:APPEARS_IN {username: $uname}]->(s)
                                    """,
                                    pid=cluster.person_id,
                                    site=rec.site,
                                    uname=rec.username,
                                )

                        # LEAKED_IN 关系
                        for src in leak_sources:
                            session.run(
                                """
                                MERGE (l:LeakSource {name: $src})
                                MERGE (p)-[:LEAKED_IN]->(l)
                                """,
                                pid=cluster.person_id, src=src,
                            )

            await asyncio.to_thread(_write)
            logger.info(f"Step5 Neo4j 写入完成: {len(clusters)} 个 Person 节点")
        except Exception as e:
            logger.warning(f"Neo4j 写入失败（降级跳过）: {e}")

    # ============================================
    # 资源清理
    # ============================================
    def close(self):
        """关闭所有连接"""
        if self._neo4j_driver is not None:
            try:
                self._neo4j_driver.close()
            except Exception:
                pass
            self._neo4j_driver = None
        if self._milvus_collection is not None:
            try:
                from pymilvus import connections
                connections.disconnect("sentinel")
            except Exception:
                pass
            self._milvus_collection = None
