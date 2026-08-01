"""SENTINEL-OSINT 璺ㄦ簮瀹炰綋娑堟鏈嶅姟

灏嗗涓?OSINT 宸ュ叿鐨勮緭鍑鸿仛绫讳负缁熶竴鐨勪汉鐗╁疄浣擄紝骞跺啓鍏?Neo4j 鍥捐氨銆?

鑱氱被娴佺▼锛? 姝ワ級锛?
    Step 1  绮剧‘涓婚敭鍒嗙粍锛坋mail / username锛?
    Step 2  妯＄硦鍚堝苟锛坮apidfuzz 鐩镐技搴?> 88锛岄偖绠卞墠缂€鍖归厤锛?
    Step 3  浜鸿劯浜ゅ弶楠岃瘉锛圕ompreFace embed 鈫?Milvus cosine < 0.15锛?
    Step 4  缃俊搴﹁绠楋紙0.3*婧愭暟/5 + 0.4*鏈夋硠闇?+ 0.3*鏈夊ご鍍忥紝涓婇檺 1.0锛?
    Step 5  鍐欏叆 Neo4j 鍥捐氨锛圥erson + USES_EMAIL/REGISTERED_ON/APPEARS_IN/LEAKED_IN锛?

鎵€鏈夊閮ㄤ緷璧栵紙Neo4j / Milvus / CompreFace锛夊欢杩熷垵濮嬪寲锛屼笉鍙敤鏃朵紭闆呴檷绾с€?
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
# 鏁版嵁绫?
# ============================================
@dataclass
class OSINTRecord:
    """鍗曟潯 OSINT 璁板綍锛堟潵鑷煇涓伐鍏风殑缁撴灉锛?""
    source: str               # spiderfoot, maigret, holehe, leaky, dump_hub, compreface...
    site: str                 # github, linkedin, etc.
    username: str = None
    email: str = None
    realname: str = None
    location: str = None
    avatar_url: str = None
    timestamp: str = None
    extra: dict = field(default_factory=dict)  # 棰濆瀛楁锛堟硠闇插瘑鐮?hash 绛夛級


@dataclass
class PersonCluster:
    """鑱氱被鍚庣殑浜虹墿瀹炰綋"""
    person_id: str
    records: List[OSINTRecord] = field(default_factory=list)
    confidence: float = 0.0
    matched_by: List[str] = field(default_factory=list)  # email, username, face...


# ============================================
# PersonResolver 璺ㄦ簮瀹炰綋娑堟
# ============================================
class PersonResolver:
    """璺ㄦ簮瀹炰綋娑堟鏈嶅姟

    鎺ユ敹澶氫釜 OSINTRecord锛岃仛绫讳负 PersonCluster锛屽啓鍏?Neo4j 鍥捐氨銆?
    鎵€鏈夊閮ㄨ繛鎺ュ欢杩熷垵濮嬪寲锛屼笉鍙敤鏃惰烦杩囧搴旀楠ゃ€?
    """

    # 妯＄硦鍚堝苟闃堝€?
    FUZZ_THRESHOLD = 88
    # Milvus 浜鸿劯 cosine 璺濈闃堝€硷紙瓒婂皬瓒婄浉浼硷級
    FACE_DISTANCE_THRESHOLD = 0.15

    def __init__(
        self,
        neo4j_url: str = "bolt://localhost:7687",
        neo4j_user: str = "neo4j",
        neo4j_pass: str = "password",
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

        # 寤惰繜鍒濆鍖栨爣蹇?
        self._neo4j_driver = None
        self._milvus_collection = None
        self._neo4j_tried = False
        self._milvus_tried = False
        self.neo4j_available = False
        self.milvus_available = False
        self.compreface_available = False
        # CompreFace 鍙敤鎬у湪棣栨璋冪敤 _get_face_embed 鏃舵帰娴?

    # ============================================
    # 寤惰繜杩炴帴
    # ============================================
    def _connect_neo4j(self):
        """寤惰繜杩炴帴 Neo4j锛堝け璐ラ檷绾э級"""
        if self._neo4j_tried:
            return
        self._neo4j_tried = True
        try:
            from neo4j import GraphDatabase
            self._neo4j_driver = GraphDatabase.driver(
                self.neo4j_url,
                auth=(self.neo4j_user, self.neo4j_pass),
            )
            # 楠岃瘉杩炴帴
            self._neo4j_driver.verify_connectivity()
            self.neo4j_available = True
            logger.info("Neo4j 杩炴帴鎴愬姛锛屽浘璋卞啓鍏ュ凡鍚敤")
        except Exception as e:
            logger.warning(f"Neo4j 涓嶅彲鐢紝璺宠繃鍥捐氨鍐欏叆: {e}")
            self.neo4j_available = False
            self._neo4j_driver = None

    def _connect_milvus(self):
        """寤惰繜杩炴帴 Milvus锛堝け璐ラ檷绾э級"""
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
                logger.info("Milvus 杩炴帴鎴愬姛锛屼汉鑴告悳绱㈠凡鍚敤")
            else:
                logger.warning(f"Milvus 闆嗗悎 {collection_name} 涓嶅瓨鍦紝璺宠繃浜鸿劯鎼滅储")
                self.milvus_available = False
        except Exception as e:
            logger.warning(f"Milvus 涓嶅彲鐢紝璺宠繃浜鸿劯鎼滅储: {e}")
            self.milvus_available = False
            self._milvus_collection = None

    # ============================================
    # CompreFace 浜鸿劯宓屽叆
    # ============================================
    async def _get_face_embed(self, image_url_or_path: str) -> Optional[List[float]]:
        """璋冪敤 CompreFace REST API 鑾峰彇浜鸿劯宓屽叆鍚戦噺

        鏀寔鏈湴鏂囦欢璺緞鎴?HTTP URL銆傚け璐ヨ繑鍥?None銆?
        """
        if not self.compreface_api_key:
            logger.debug("CompreFace API Key 鏈厤缃紝璺宠繃浜鸿劯宓屽叆")
            return None

        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
                # 鍒ゆ柇鏄湰鍦拌矾寰勮繕鏄?URL
                if image_url_or_path.startswith(("http://", "https://")):
                    # URL: 涓嬭浇鍥剧墖鍚庝笂浼?
                    img_resp = await client.get(image_url_or_path)
                    if img_resp.status_code != 200:
                        return None
                    img_bytes = img_resp.content
                    files = {"file": ("image.jpg", img_bytes, "image/jpeg")}
                else:
                    # 鏈湴鏂囦欢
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
                    logger.warning(f"CompreFace 杩斿洖 {resp.status_code}")
                    self.compreface_available = False
                    return None
                self.compreface_available = True
                data = resp.json()
                # CompreFace recognition 杩斿洖 result[0].subjects[0].similarity
                # embed 鎺ュ彛闇€瑕佺敤 /api/v1/faces锛岃繖閲岀敤 recognition 鍋氳繎浼?
                faces = data.get("result", [])
                if not faces:
                    return None
                # 鍙栫涓€涓汉鑴哥殑宓屽叆锛圕ompreFace 涓嶇洿鎺ヨ繑鍥?embed锛岀敤 subject 鍋氳繎浼煎尮閰嶏級
                subjects = faces[0].get("subjects", [])
                if subjects:
                    # 杩斿洖鐩镐技搴︿俊鎭緵 Milvus 鎼滅储浣跨敤
                    return {
                        "matched_subject": subjects[0].get("subject"),
                        "similarity": subjects[0].get("similarity", 0.0),
                    }
                return None
        except Exception as e:
            logger.warning(f"CompreFace 浜鸿劯宓屽叆澶辫触: {e}")
            self.compreface_available = False
            return None

    async def _milvus_search(self, embed: Any, top_k: int = 5) -> List[dict]:
        """Milvus 浜鸿劯鍚戦噺鎼滅储

        鎼滅储鐩镐技浜鸿劯锛岃繑鍥?top_k 缁撴灉銆俥mbed 搴斾负娴偣鍚戦噺銆?
        """
        if not self.milvus_available:
            return []
        if not isinstance(embed, list):
            return []
        try:
            from pymilvus import connections
            # 纭繚杩炴帴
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
            logger.warning(f"Milvus 鎼滅储澶辫触: {e}")
            return []

    # ============================================
    # 涓绘柟娉?
    # ============================================
    async def resolve(self, records: List[OSINTRecord]) -> List[PersonCluster]:
        """涓绘柟娉曪細鑱氱被澶氭潯 OSINTRecord 涓?PersonCluster

        鎵ц 5 姝ユ祦绋嬶紝澶栭儴渚濊禆涓嶅彲鐢ㄦ椂璺宠繃瀵瑰簲姝ラ銆?
        """
        if not records:
            return []

        # Step 1: 绮剧‘涓婚敭鍒嗙粍
        clusters = self._step1_exact_grouping(records)

        # Step 2: 妯＄硦鍚堝苟
        clusters = self._step2_fuzzy_merge(clusters)

        # Step 3: 浜鸿劯浜ゅ弶楠岃瘉
        clusters = await self._step3_face_verify(clusters)

        # Step 4: 缃俊搴﹁绠?
        for c in clusters:
            c.confidence = self._compute_confidence(c)

        # Step 5: 鍐欏叆 Neo4j
        await self._write_neo4j(clusters)

        return clusters

    # ============================================
    # Step 1: 绮剧‘涓婚敭鍒嗙粍
    # ============================================
    def _step1_exact_grouping(self, records: List[OSINTRecord]) -> List[PersonCluster]:
        """鎸?email / username 绮剧‘鍒嗙粍"""
        clusters: List[PersonCluster] = []
        # key -> cluster index
        email_map: Dict[str, int] = {}
        username_map: Dict[str, int] = {}

        for rec in records:
            placed = False
            # 鍏堟寜 email 鍖归厤
            if rec.email:
                key = rec.email.lower().strip()
                if key in email_map:
                    clusters[email_map[key]].records.append(rec)
                    placed = True
            # 鍐嶆寜 username 鍖归厤
            if not placed and rec.username:
                key = rec.username.lower().strip()
                if key in username_map:
                    clusters[username_map[key]].records.append(rec)
                    placed = True
            # 鏂板缓 cluster
            if not placed:
                pid = f"person_{uuid.uuid4().hex[:12]}"
                cluster = PersonCluster(person_id=pid, records=[rec])
                idx = len(clusters)
                clusters.append(cluster)
                if rec.email:
                    email_map[rec.email.lower().strip()] = idx
                if rec.username:
                    username_map[rec.username.lower().strip()] = idx
                # 璁板綍鍖归厤鏂瑰紡
                if rec.email:
                    cluster.matched_by.append("email")
                if rec.username:
                    cluster.matched_by.append("username")

        logger.info(f"Step1 绮剧‘鍒嗙粍: {len(records)} 鏉¤褰?-> {len(clusters)} 涓皣")
        return clusters

    # ============================================
    # Step 2: 妯＄硦鍚堝苟
    # ============================================
    def _step2_fuzzy_merge(self, clusters: List[PersonCluster]) -> List[PersonCluster]:
        """浣跨敤 rapidfuzz 妯＄硦鍚堝苟鐩镐技绨?""
        if len(clusters) <= 1:
            return clusters
        try:
            from rapidfuzz import fuzz
        except ImportError:
            logger.warning("rapidfuzz 鏈畨瑁咃紝璺宠繃妯＄硦鍚堝苟")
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
                        # 鍚堝苟 j 鍒?i
                        clusters[i].records.extend(clusters[j].records)
                        clusters[j] = None
                        changed = True
            # 娓呯悊 None
            clusters = [c for c in clusters if c is not None]

        logger.info(f"Step2 妯＄硦鍚堝苟: -> {len(clusters)} 涓皣")
        return clusters

    def _should_merge(self, a: PersonCluster, b: PersonCluster, fuzz) -> bool:
        """鍒ゆ柇涓や釜绨囨槸鍚﹀簲璇ュ悎骞?""
        # 閭鍓嶇紑鍖归厤锛堢浉鍚屽墠缂€涓嶅悓鍩熷悕锛?
        a_emails = [r.email.lower() for r in a.records if r.email]
        b_emails = [r.email.lower() for r in b.records if r.email]
        for ea in a_emails:
            for eb in b_emails:
                if ea == eb:
                    return True
                # 鎻愬彇鍓嶇紑姣旇緝
                prefix_a = ea.split("@")[0]
                prefix_b = eb.split("@")[0]
                if prefix_a == prefix_b:
                    if "email_prefix" not in a.matched_by:
                        a.matched_by.append("email_prefix")
                    return True
                # rapidfuzz 妯＄硦鍖归厤
                if fuzz.ratio(prefix_a, prefix_b) > self.FUZZ_THRESHOLD:
                    if "fuzzy_email" not in a.matched_by:
                        a.matched_by.append("fuzzy_email")
                    return True

        # username 妯＄硦鍖归厤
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

        # realname 妯＄硦鍖归厤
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
    # Step 3: 浜鸿劯浜ゅ弶楠岃瘉
    # ============================================
    async def _step3_face_verify(self, clusters: List[PersonCluster]) -> List[PersonCluster]:
        """浜鸿劯浜ゅ弶楠岃瘉锛欳ompreFace embed 鈫?Milvus 鎼滅储"""
        if not clusters:
            return clusters

        # 妫€鏌?CompreFace 鏄惁閰嶇疆
        if not self.compreface_api_key:
            logger.info("Step3 璺宠繃浜鸿劯楠岃瘉: CompreFace API Key 鏈厤缃?)
            return clusters

        # 鍏堝皾璇曡繛鎺?Milvus
        self._connect_milvus()
        if not self.milvus_available:
            logger.info("Step3 璺宠繃浜鸿劯楠岃瘉: Milvus 涓嶅彲鐢?)

        merged = set()
        for i, cluster in enumerate(clusters):
            if i in merged:
                continue
            # 鎵剧皣涓涓€涓湁澶村儚鐨勮褰?
            avatar = None
            for rec in cluster.records:
                if rec.avatar_url:
                    avatar = rec.avatar_url
                    break
            if not avatar:
                continue
            # 鑾峰彇浜鸿劯宓屽叆
            embed = await self._get_face_embed(avatar)
            if embed is None:
                continue

            # 濡傛灉鏄?CompreFace recognition 缁撴灉锛堝瓧鍏稿舰寮忥級锛岀洿鎺ョ敤鍖归厤鐨?subject 鍚堝苟
            if isinstance(embed, dict) and embed.get("matched_subject"):
                matched_subject = embed["matched_subject"]
                similarity = float(embed.get("similarity", 0.0))
                if similarity > (1.0 - self.FACE_DISTANCE_THRESHOLD):
                    # 鎵惧埌鍖归厤鐨勭皣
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

            # 濡傛灉鏄悜閲忓舰寮忥紝鐢?Milvus 鎼滅储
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

        # 绉婚櫎宸插悎骞剁殑绨?
        result = [c for idx, c in enumerate(clusters) if idx not in merged]
        logger.info(f"Step3 浜鸿劯楠岃瘉: {len(clusters)} -> {len(result)} 涓皣")
        return result

    # ============================================
    # Step 4: 缃俊搴﹁绠?
    # ============================================
    def _compute_confidence(self, cluster: PersonCluster) -> float:
        """璁＄畻缃俊搴?

        鍏紡: 0.3*(婧愭暟/5) + 0.4*鏈夋硠闇?+ 0.3*鏈夊ご鍍忥紝涓婇檺 1.0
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
    # Step 5: 鍐欏叆 Neo4j 鍥捐氨
    # ============================================
    async def _write_neo4j(self, clusters: List[PersonCluster]) -> None:
        """鍐欏叆 Neo4j 鍥捐氨

        鍒涘缓 Person 鑺傜偣 + USES_EMAIL / REGISTERED_ON / APPEARS_IN / LEAKED_IN 鍏崇郴銆?
        涓嶅彲鐢ㄦ椂璺宠繃銆?
        """
        self._connect_neo4j()
        if not self.neo4j_available or self._neo4j_driver is None:
            logger.info("Step5 璺宠繃 Neo4j 鍐欏叆: 涓嶅彲鐢?)
            return

        try:
            def _write():
                with self._neo4j_driver.session() as session:
                    for cluster in clusters:
                        # 鎻愬彇瀹炰綋淇℃伅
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

                        # 鍒涘缓 Person 鑺傜偣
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

                        # USES_EMAIL 鍏崇郴
                        for email in emails:
                            session.run(
                                """
                                MERGE (e:Email {address: $email})
                                MERGE (p)-[:USES_EMAIL]->(e)
                                """,
                                pid=cluster.person_id, email=email,
                            )

                        # REGISTERED_ON 鍏崇郴
                        for site in sites:
                            session.run(
                                """
                                MERGE (s:Site {name: $site})
                                MERGE (p)-[:REGISTERED_ON]->(s)
                                """,
                                pid=cluster.person_id, site=site,
                            )

                        # APPEARS_IN 鍏崇郴锛坲sername 鍦ㄦ煇绔欑偣鍑虹幇锛?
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

                        # LEAKED_IN 鍏崇郴
                        for src in leak_sources:
                            session.run(
                                """
                                MERGE (l:LeakSource {name: $src})
                                MERGE (p)-[:LEAKED_IN]->(l)
                                """,
                                pid=cluster.person_id, src=src,
                            )

            await asyncio.to_thread(_write)
            logger.info(f"Step5 Neo4j 鍐欏叆瀹屾垚: {len(clusters)} 涓?Person 鑺傜偣")
        except Exception as e:
            logger.warning(f"Neo4j 鍐欏叆澶辫触锛堥檷绾ц烦杩囷級: {e}")

    # ============================================
    # 璧勬簮娓呯悊
    # ============================================
    def close(self):
        """鍏抽棴鎵€鏈夎繛鎺?""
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
