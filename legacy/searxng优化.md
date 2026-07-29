SearXNG 搜不到东西，很多时候不是"它不行"，而是它作为一个**元搜索引擎**——自己不建索引，只是把你的查询转发给 Google/Bing/DDG 等上游，再把结果聚合回来——所以**上游引擎是否可用、查询词是否精准、返回结果是否被模型正确消费**，这三层只要有一层拉胯，整体就显得"搜了一堆没用的"。

模型连搜好几次还是垃圾，本质是**它在用自然语言原句去打 SearXNG**，而 SearXNG 的 API 更吃"经过设计的短查询 + 参数约束"。下面按三层给你排查和改善方案。

## 一、先确认 SearXNG 实例本身有没有返回好结果

很多"SearXNG 不好用"其实是实例配置有问题，跟模型无关。

**1. 启用的引擎在你网络环境下是否可用**

SearXNG 默认启用几十个引擎，但在国内网络或某些 VPS 上，Google 等引擎经常被墙或被限流。一篇排查文章直接指出："默认开启的 88 种国内都不能访问，并且会造成响应延迟"。如果你用的是默认配置，实际可能只有少数引擎在干活，甚至可能全挂。

建议在 `settings.yml` 里**只保留你网络能稳定访问的引擎**：

```yaml
use_default_settings: true
search:
  formats:
    - html
    - json
engines:
  - name: bing
    disabled: false
  - name: baidu
    disabled: false
  - name: sogou
    disabled: false
  - name: duckduckgo
    disabled: false
  - name: wikipedia
    disabled: false
```

英文环境或 VPS 出海的话，把 google、brave、ddg 打开就好。

**2. 你的服务器 IP 是否被上游封了**

VPS 的 IP 段经常被 Google 等标记为可疑，返回 CAPTCHA 或空结果。表现就是：浏览器里搜中文没问题，但 SearXNG 返回的 Google 结果为空。

解法：
- 换用更稳的引擎（Bing、DDG 通常比 Google 抗封锁）
- 在 `server` 设置里改用 `method: "POST"` 减少指纹
- 让 SearXNG 的出站请求走代理（在 `outgoing.proxies` 里配置）

**3. JSON API 是否真的开了**

AI 调用 SearXNG 必须走 `/search?format=json`。如果 `settings.yml` 里 `search.formats` 没加 `json`，AI 拿到的是 HTML 页面源码——这就是"模型搜到一堆没用的东西"的最常见原因，它在解析网页 HTML 而不是结构化结果。

```yaml
search:
  formats:
    - html
    - json
```

改完重启容器。可以用 curl 验证：

```bash
curl "http://localhost:8888/search?q=测试&format=json" | jq '.results[:3]'
```

如果返回的是 JSON 数组就有救，如果返回 HTML 那就是没开。

---

## 二、AI 调用时的查询优化（这是"搜几次都没用"的核心）

模型拿 SearXNG 当搜索 API 用时，光扔一句自然语言过去是不够的。**SearXNG 的 API 支持一系列参数，能显著提升召回质量**：

| 参数 | 作用 | 示例 |
|---|---|---|
| `q` | 查询词 | `q=rust+async` |
| `categories` | 限定引擎类别 | `categories=it` / `packages` / `scientific+publications` |
| `engines` | 指定具体引擎 | `engines=google,bing` |
| `time_range` | 时间范围 | `time_range=month` |
| `language` | 结果语言 | `language=zh` |

> 💡 `time_range=month` 这一项对 AI agent 特别有用——一个 RAG 流水线如果抓回三年前的 stale 结果，比没搜还糟。

**给模型的调用建议（如果你在写 prompt 或 agent 工具）**：

1. **把自然语言问题改写成短关键词**。比如用户问"2026 年最好的开源向量数据库有哪些"，查询词应该是 `q=best+open+source+vector+database+2026`，而不是原句。
2. **按场景选 categories**：
   - 搜技术文档 → `categories=it`
   - 搜 npm 包 → `categories=packages`
   - 搜学术论文 → `categories=scientific+publications`
   - 通用 → `categories=general`
3. **限定语言**：中文搜索一定带 `language=zh`，否则 DDG/Google 默认返回英文占大头。
4. **只取 top 3-5 条**：SearXNG 的 skill 文档明确建议"Limit to top 3-5 results"，因为：
   - 片段（snippet）通常已经包含答案
   - 只在这 3-5 条都不够时，才用 `web_fetch` 抓其中 1-2 篇全文
   - 更多结果 = 更多 token 浪费

示例调用：

```bash
curl -s "http://localhost:8888/search?q=open+source+vector+database&categories=it&time_range=year&language=en&format=json" | jq '.results[0:5] | .[] | {title, url, content}'
```

---

## 三、Agent 工作流层面的改善

如果你是在 Dify、LiteLLM、n8n 或其它 agent 框架里集成 SearXNG，"搜几次都没用"往往是工作流没设计好：

**🔧 查询改写节点**：在调用 SearXNG 前，让一个轻量模型先把用户问题改写成 2-3 个短查询（不同角度），并行打 SearXNG，而不是反复用同一句原话搜。

**🔧 结果过滤节点**：SearXNG 返回后，先按 `score` 或 `engines` 字段过滤，比如只要来自 google/bing/ddg 的结果，丢掉来自 marginalia 之类自建索引引擎的冷门结果（除非你搜的就是小众内容）。

**🔧 限流器问题**：如果你私有部署的实例对 AI agent 开启了 `limiter: true`，agent 的高频请求会被当成爬虫直接 403 或 429。**私有单用户实例建议关掉 limiter**：

```yaml
server:
  limiter: false
```

公开实例千万别关，会变成别人的免费代理。

**🔧 缓存**：对相同或相似查询启用缓存，避免模型反复打同一关键词时重复请求上游被限流。

---

## 快速自检清单

按顺序过一遍，定位是哪一层的问题：

1. **浏览器打开你的 SearXNG 实例，手动搜一个词** → 如果结果就很少/很差，是**引擎配置问题**（跳到第一节）
2. **curl 打 `format=json`** → 如果返回 HTML，是 **JSON 没开**；如果返回空 results 数组，是**上游引擎挂了**
3. **JSON 正常但模型消费不好** → 是**查询词和参数问题**（第二节）
4. **单次结果 OK 但 agent 反复搜都烂** → 是**工作流设计问题**（第三节）

> ⚠️ 一个常被忽略的点：SearXNG 本身就是"聚合给你看，你自己判断"的工具，**它不保证比 Google 单搜更准**。文章里也直言"SearXNG 目前还做不到比 Google 搜得准，但它不是黑盒"。所以如果你期望的是"模型问一句就能拿到完美答案"，纯 SearXNG 方案可能本来就不合适——这种场景 Tavily 这类专为 AI 设计的结构化搜索 API 命中率更高，代价是每月 $20 左右。SearXNG 的价值在隐私、免费、可控，不在"开箱即用的精准"。

按上面配置改完后，绝大多数"搜不到东西"的情况都会消失。如果改完还是不行，把你的 `settings.yml` 引擎部分和一次典型查询的返回结果贴出来，能更准确定位。