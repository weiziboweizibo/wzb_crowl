# Crowl 妗岄潰瀹犵墿 AI 鈥?绯荤粺鏋舵瀯鏂囨。

> **鐗堟湰**锛歷3.0锛?026-07-30锛屽叏閲忛噸鍐欙紝5000+ 琛岋級
> **鑼冨洿**锛氭湰浠撳簱 `legacy/` 瀹㈡埛绔?+ `server/` 鏈嶅姟鍣ㄧ瀹屾暣鏋舵瀯瀹炵幇
> **鍝佺墝**锛欳rowl锛圕rowl妗岄潰瀹犵墿锛?> **缁存姢**锛氬熀浜庢簮鐮侀€愯鍒嗘瀽缂栧啓锛屾墍鏈夎鏁颁笌璁℃暟鍧囬€氳繃鑴氭湰楠岃瘉
> **娓叉煋寮曟搸**锛歎nreal Engine 5.8锛堥珮淇濈湡 PBR锛? Electron + Three.js锛堣交閲?Blockbench锛夊弻鍚庣

---

## 鐩綍

1. [绯荤粺姒傝堪](#1-绯荤粺姒傝堪)
2. [鏁翠綋鏋舵瀯鍥綸(#2-鏁翠綋鏋舵瀯鍥?
3. [瀹㈡埛绔惎鍔ㄥ櫒锛圕++锛塢(#3-瀹㈡埛绔惎鍔ㄥ櫒c)
4. [瀹㈡埛绔?Electron 涓昏繘绋媇(#4-瀹㈡埛绔?electron-涓昏繘绋?
5. [瀹㈡埛绔墠绔?UI](#5-瀹㈡埛绔墠绔?ui)
6. [瀹㈡埛绔悗绔牳蹇僝(#6-瀹㈡埛绔悗绔牳蹇?
7. [瀹㈡埛绔厤缃郴缁焆(#7-瀹㈡埛绔厤缃郴缁?
8. [ServerProxy 杩滅▼浠ｇ悊](#8-serverproxy-杩滅▼浠ｇ悊)
9. [UE5 / Three.js 3D 娓叉煋妗ユ帴](#9-ue5--threejs-3d-娓叉煋妗ユ帴)
10. [MCP WebSocket 瀹㈡埛绔痌(#10-mcp-websocket-瀹㈡埛绔?
11. [LLM 瀹㈡埛绔郴缁焆(#11-llm-瀹㈡埛绔郴缁?
12. [MCP 宸ュ叿绯荤粺](#12-mcp-宸ュ叿绯荤粺)
13. [Skill 鎶€鑳界郴缁焆(#13-skill-鎶€鑳界郴缁?
14. [璁板繂绯荤粺锛堝鎴风锛塢(#14-璁板繂绯荤粺瀹㈡埛绔?
15. [闊抽涓庤闊崇郴缁焆(#15-闊抽涓庤闊崇郴缁?
16. [鍞ら啋璇嶇郴缁焆(#16-鍞ら啋璇嶇郴缁?
17. [STT 璇煶璇嗗埆](#17-stt-璇煶璇嗗埆)
18. [TTS 璇煶鍚堟垚](#18-tts-璇煶鍚堟垚)
19. [瀹夊叏涓庡閿欐鏋禲(#19-瀹夊叏涓庡閿欐鏋?
20. [瀛樺偍绯荤粺](#20-瀛樺偍绯荤粺)
21. [鐩戞帶涓庣粺璁＄郴缁焆(#21-鐩戞帶涓庣粺璁＄郴缁?
22. [OpenClaw 妗ユ帴](#22-openclaw-妗ユ帴)
23. [鏈嶅姟鍣ㄤ富鍏ュ彛](#23-鏈嶅姟鍣ㄤ富鍏ュ彛)
24. [鏈嶅姟鍣ㄩ厤缃郴缁焆(#24-鏈嶅姟鍣ㄩ厤缃郴缁?
25. [LM Studio 妯″瀷绠＄悊](#25-lm-studio-妯″瀷绠＄悊)
26. [鏈嶅姟鍣ㄥ璇濊矾鐢盷(#26-鏈嶅姟鍣ㄥ璇濊矾鐢?
27. [鏈嶅姟鍣?LLM 瀹㈡埛绔痌(#27-鏈嶅姟鍣?llm-瀹㈡埛绔?
28. [鏈嶅姟鍣?MCP 浠ｇ悊](#28-鏈嶅姟鍣?mcp-浠ｇ悊)
29. [鏈嶅姟鍣ㄨ蹇嗙郴缁焆(#29-鏈嶅姟鍣ㄨ蹇嗙郴缁?
30. [鎼滅储绯荤粺](#30-鎼滅储绯荤粺)
31. [浠诲姟缂栨帓绯荤粺](#31-浠诲姟缂栨帓绯荤粺)
32. [PostgreSQL 瀛樺偍灞俔(#32-postgresql-瀛樺偍灞?
33. [SENTINEL-OSINT 鎯呮姤绯荤粺](#33-sentinel-osint-鎯呮姤绯荤粺)
34. [LangGraph 闆嗘垚](#34-langgraph-闆嗘垚)
35. [娣峰悎鏋舵瀯璺敱](#35-娣峰悎鏋舵瀯璺敱)
36. [鍙鍖栦簨浠舵€荤嚎](#36-鍙鍖栦簨浠舵€荤嚎)
37. [浜戠洏绯荤粺](#37-浜戠洏绯荤粺)
38. [璁よ瘉绯荤粺](#38-璁よ瘉绯荤粺)
39. [鏈嶅姟鍣?STT/TTS](#39-鏈嶅姟鍣?stttts)
40. [閫氫俊鍗忚璇﹁В](#40-閫氫俊鍗忚璇﹁В)
41. [鏁版嵁娴佽瑙(#41-鏁版嵁娴佽瑙?
42. [閮ㄧ讲鏋舵瀯](#42-閮ㄧ讲鏋舵瀯)
43. [鍏抽敭鎶€鏈喅绛朷(#43-鍏抽敭鎶€鏈喅绛?
44. [宸茬煡闄愬埗涓庡緟浼樺寲椤筣(#44-宸茬煡闄愬埗涓庡緟浼樺寲椤?
45. [蹇€熷弬鑰僝(#45-蹇€熷弬鑰?
46. [闄勫綍](#46-闄勫綍)

---

## 1. 绯荤粺姒傝堪

### 1.1 椤圭洰瀹氫綅

Crowl 鏄竴涓潰鍚?Windows 妗岄潰鐨勬櫤鑳藉疇鐗?AI 鍔╂墜锛屼互涓€鍙?3D 娓叉煋鐨凜rowl褰㈣薄甯搁┗妗岄潰锛屾彁渚涳細

- **鑷劧璇█瀵硅瘽**锛氬熀浜?Qwen3.6 澶фā鍨嬬殑娴佸紡瀵硅瘽锛屾敮鎸佹€濊€冭繃绋嬶紙`<think>` 鏍囩 / `reasoning_content` 瀛楁锛夊疄鏃舵樉绀?- **澶氭ā鎬佽緭鍏?*锛氭枃鏈€佸浘鐗囷紙鏈€澶?5 寮?/ 鍗曞紶 4MB锛夈€佽闊筹紙鍞ら啋璇?+ 鍛戒护褰曢煶锛?- **宸ュ叿璋冪敤**锛?5 涓?MCP 宸ュ叿锛岃鐩栨闈㈡搷浣溿€佹枃浠剁鐞嗐€丆laude Code銆佺綉鐩樸€佹悳绱€丱penClaw銆佹祻瑙堝櫒鑷姩鍖栥€侀煶涔愭挱鏀剧瓑
- **闀挎湡璁板繂**锛氬熀浜?ChromaDB + BAAI/bge-m3 鐨?1024 缁村悜閲忚蹇嗙郴缁燂紝涓夌被璁板繂锛坰emantic / episodic / summary锛?- **3D 娓叉煋**锛氬弻鍚庣璁捐鈥斺€旈粯璁?Electron + Three.js锛圔lockbench .bbmodel 妯″瀷锛夛紝鍙€?UE5.8锛堥珮淇濈湡 PBR 娓叉煋锛?- **OSINT 鎯呮姤绯荤粺**锛氭湇鍔″櫒绔嫭绔嬭繍琛岀殑 SENTINEL-OSINT 瀛愮郴缁燂紝5 闃舵璋冩煡娴佺▼锛? 涓?LLM 瀹炰緥鍗忓悓
- **璇煶鍚堟垚**锛欳hatTTS 鏈湴鍚堟垚锛屽浐瀹氶煶鑹诧紙seed=42锛?- **璺ㄨ澶囬儴缃?*锛氬鎴风绮剧畝涓烘湰鍦颁唬鐞?+ MCP 宸ュ叿 + 娓叉煋 + 闊抽锛屾墍鏈夐噸璁＄畻杩佺Щ鍒?Linux 鏈嶅姟鍣?- **瀹氭椂浠诲姟**锛氬熀浜?PostgreSQL 鎸佷箙鍖栫殑瀹氭椂浠诲姟缂栨帓锛屾敮鎸佸伐鍏疯皟鐢ㄥ惊鐜?- **瀛?Agent**锛氶€掑綊瀛?Agent 鎵ц锛屾敮鎸佷笂涓嬫枃闅旂鍜屽祵濂椾簨浠舵祦閫忎紶
- **娣卞害鎼滅储**锛氬杞悳绱?+ LLM 椹卞姩鐨勬煡璇㈡敼鍐?+ 缁撴灉鍚堟垚锛屾敮鎸佸瓙浜嬩欢瀹炴椂鎺ㄩ€?- **鍙鍖?*锛氳妭鐐瑰浘璋憋紙涓?Agent銆佸瓙 Agent銆佸伐鍏凤級瀹炴椂浜嬩欢鎬荤嚎锛孲SE 鎺ㄩ€?
### 1.2 鏍稿績鑳藉姏鐭╅樀

| 鑳藉姏鍩?| 瀹㈡埛绔疄鐜?| 鏈嶅姟鍣ㄥ疄鐜?| 澶囨敞 |
|--------|-----------|-----------|------|
| LLM 鎺ㄧ悊 | LM Studio锛堟湰鍦?fallback锛?| LM Studio (Qwen3.6, 杩滅▼浼樺厛) | OpenAI 鍏煎 API |
| 瀵硅瘽鍘嗗彶 | 鍐呭瓨 + 鏈嶅姟鍣ㄦ寔涔呭寲 | PostgreSQL + 鍐呭瓨闄嶇骇 | 6 寮犺〃 |
| 闀挎湡璁板繂 | ChromaDB 鏈湴鍓湰 | ChromaDB 涓诲瓨鍌?+ 鍚屾 | bge-m3, 1024 缁?|
| STT | faster-whisper (base) | faster-whisper (base) | int8 / CPU |
| TTS | ChatTTS (CPU) | ChatTTS (CPU) | seed=42, speed=1.0 |
| 鍞ら啋璇?| VAD + Whisper | 鈥?| 7 涓敜閱掕瘝鍙樹綋 |
| MCP 宸ュ叿 | desktop_action_server (34 宸ュ叿) | mcp_proxy (23 schema) | 鍏?35 宸ュ叿 |
| 3D 娓叉煋 | Three.js / UE5 | 鈥?| 鍙屽悗绔?|
| 鎼滅储 | 杞彂 | SearXNG (8888) | Bing/鐧惧害/Brave |
| OSINT | 鈥?| SENTINEL-OSINT (8003-8008) | 5 闃舵 |
| 鏁版嵁搴?| SQLite锛堟湰鍦帮級 | PostgreSQL + ChromaDB | 7 琛?|
| 閮ㄧ讲 | Windows 瀹夎鍖?| SSH 绠￠亾骞惰涓婁紶 | 16 骞跺彂 |
| 浠诲姟缂栨帓 | 杞彂 | PostgreSQL 鎸佷箙鍖?+ 璋冨害鍣?| 宸ュ叿璋冪敤寰幆 |
| 瀛?Agent | 杞彂 | 閫掑綊鎵ц + 涓婁笅鏂囬殧绂?| 宓屽浜嬩欢娴?|
| 娣卞害鎼滅储 | 杞彂 | 澶氳疆鎼滅储 + LLM 鍚堟垚 | 鐙珛 messages |
| 鍙鍖?| 杞彂 | 浜嬩欢鎬荤嚎 + SSE | 鑺傜偣鍥捐氨 |
| 浜戠洏 | 杞彂 | zstd-22 鍘嬬缉瀛樺偍 | 娴佸紡涓婁紶/涓嬭浇 |
| LangGraph | 杞彂 | ReAct Agent + SqliteSaver | 浜哄湪鍥炶矾 |
| 鏂囨。瑙ｆ瀽 | 鏈湴 + 鏈嶅姟鍣ㄦ贩鍚?| docling/MinerU/pypdfium2 | 澶氱骇 fallback |
| UI-TARS | 鎴浘+鎵ц | GPU 鎺ㄧ悊 | 娣峰悎鏋舵瀯 |
| Claude Code | cc-haha CLI | 妯″瀷璋冨害缈昏瘧灞?| Qwythos 妯″瀷 |
| OpenClaw | CLI 瀛愯繘绋?| CLI 瀛愯繘绋?| 澶氭笭閬撶綉鍏?|
| Browser-Use | 瀛愯繘绋嬮殧绂?| 鈥?| Playwright |
| 闊充箰 | Go 鍚庣 + Electron | 鈥?| 14 宸ュ叿 |

### 1.3 浠ｇ爜瑙勬ā

缁?`Get-Content | Measure-Object` 涓ユ牸缁熻鐨勫叧閿枃浠惰鏁帮細

| 鏂囦欢 | 琛屾暟 | 鐢ㄩ€?|
|------|------|------|
| `legacy/backend/stats/code_stats.py` | 1243 | 浠ｇ爜缁熻锛坰cc + lizard + SHA1 鍘婚噸锛?|
| `legacy/backend/mcp/claude_code_tool.py` | 1432 | Claude Code 宸ュ叿锛? 宸ュ叿锛?|
| `legacy/backend/llm/ollama_client.py` | 1478 | 瀹㈡埛绔?LLM 瀹㈡埛绔?+ 涓婁笅鏂囧帇缂?|
| `legacy/backend/main.py` | 2629 | 瀹㈡埛绔悗绔富鍏ュ彛锛?2+ 璺敱锛?|
| `legacy/backend/mcp/desktop_action_server.py` | 1022 | MCP 宸ュ叿鏈嶅姟鍣紙34 宸ュ叿锛?|
| `legacy/backend/mcp/music_tools.py` | 1188 | 闊充箰宸ュ叿锛?4 宸ュ叿锛?|
| `legacy/backend/mcp/file_tools.py` | 1411 | 鏂囦欢鎿嶄綔宸ュ叿锛? 宸ュ叿锛?|
| `legacy/backend/mcp/browser_use_tool.py` | 738 | 娴忚鍣ㄨ嚜鍔ㄥ寲锛? 宸ュ叿锛?|
| `legacy/backend/mcp/ui_tars_executor.py` | 651 | UI-TARS 鎵ц鍣?|
| `legacy/backend/mcp_ws_client.py` | 617 | MCP WebSocket 瀹㈡埛绔紙HMAC锛?|
| `legacy/backend/monitoring/system_monitor.py` | 562 | 绯荤粺鐩戞帶 |
| `legacy/backend/openclaw_bridge.py` | 403 | OpenClaw 妗ユ帴 |
| `legacy/backend/proxy.py` | 420 | ServerProxy锛堣繛鎺ユ睜 + 鏂矾鍣級 |
| `legacy/backend/ue_bridge.py` | 306 | UE5/3D 娓叉煋妗ユ帴 |
| `legacy/backend/config.py` | 347 | 瀹㈡埛绔厤缃紙11 绫伙級 |
| `legacy/backend/metrics/token_speed_tracker.py` | 398 | Token 閫熷害杩借釜 |
| `legacy/backend/wake_word/wake_detector.py` | 406 | 鍞ら啋璇嶆娴?|
| `legacy/backend/memory/memory_manager.py` | 297 | 璁板繂绠＄悊 |
| `legacy/backend/memory/vector_store.py` | 204 | ChromaDB 鍚戦噺瀛樺偍 |
| `legacy/backend/memory/embedding_helper.py` | 152 | BAAI/bge-m3 宓屽叆 |
| `server/backend/chat/router.py` | 1363 | 鏈嶅姟鍣ㄨ亰澶╄矾鐢憋紙6 绔偣锛?|
| `server/backend/llm/client.py` | 1137 | 鏈嶅姟鍣?LLM 瀹㈡埛绔紙鏃犵姸鎬侊級 |
| `server/backend/mcp_proxy/router.py` | 1126 | MCP 浠ｇ悊璺敱锛?3 宸ュ叿 schema锛?|
| `server/backend/search/deep_search.py` | 1282 | 娣卞害鎼滅储缂栨帓 |
| `server/backend/search/searxng_client.py` | 567 | SearXNG 瀹㈡埛绔?|
| `server/backend/model_manager.py` | 974 | LM Studio 鐢熷懡鍛ㄦ湡 |
| `server/backend/langgraph_integration/tool_dispatcher.py` | 777 | 宸ュ叿璋冨害鍣?|
| `server/backend/tasks/orchestrator.py` | 641 | 浠诲姟缂栨帓鍣?|
| `server/backend/storage/postgres.py` | 600+ | PostgreSQL 杩炴帴姹?|
| `server/backend/visualization/event_bus.py` | 580 | 鍙鍖栦簨浠舵€荤嚎 |
| `server/backend/main.py` | 555 | 鏈嶅姟鍣ㄤ富鍏ュ彛锛?4 璺敱鎸傝浇锛?|
| `server/backend/config.py` | 260 | 鏈嶅姟鍣ㄩ厤缃?|
| `server/backend/hybrid/router.py` | 486 | 娣峰悎鏋舵瀯璺敱 |
| `server/backend/cloud_drive/storage.py` | 455 | 浜戠洏瀛樺偍锛坺std-22锛?|
| `server/backend/openclaw/bridge.py` | 386 | OpenClaw 妗ユ帴 |
| `server/backend/storage/schema.sql` | 103 | 7 寮犺〃瀹氫箟 |
| `server/backend/llm/stream_parser.py` | 155 | SSE 鎬濊€冩祦瑙ｆ瀽鐘舵€佹満 |

鍚堣鏍稿績婧愮爜绾?**35000+ 琛?*锛堜笉鍚?UE5 C++銆丠TML銆丆SS銆佷緷璧栧簱锛夈€?
### 1.4 璁捐鍝插

1. **瀹㈡埛绔簿绠€锛屾湇鍔″櫒鎵挎媴**锛氭墍鏈夐噸璁＄畻锛圠LM/璁板繂/STT/鎼滅储/OSINT锛夎縼绉诲埌 Linux 鏈嶅姟鍣紝瀹㈡埛绔粎淇濈暀鏈湴浠ｇ悊 + MCP 宸ュ叿 + 娓叉煋 + 闊抽
2. **杩滅▼浼樺厛锛屾湰鍦板厹搴?*锛歀M Studio 瀹㈡埛绔紭鍏堣皟鐢ㄨ繙绋嬬粺涓€鍚庣锛岃繛涓嶄笂鏃惰嚜鍔ㄥ洖閫€鏈湴 LM Studio锛? 鍒嗛挓寮哄埗鏈湴妯″紡閬垮厤鍙嶅鎺㈡祴锛?3. **鍘熷瓙鎿嶄綔 + 鏂矾鍣?+ 4 绾ч檷绾?*锛氭墍鏈夊叧閿?IO 璧?`atomic_write`锛屾墍鏈夊閮ㄨ皟鐢ㄥ寘瑁规柇璺櫒锛屽け璐ユ寜 4 绾ч檷绾э紙NORMAL 鈫?DEGRADED 鈫?CRITICAL 鈫?OFFLINE锛?4. **杩佺Щ鍙嬪ソ**锛氭墍鏈夎矾寰勫熀浜?`Path(__file__).resolve().parent.parent`锛屼笉浣跨敤缁濆璺緞锛屾暣涓?`legacy/` 鐩綍鍙暣浣撹縼绉?5. **鏃ュ織璇﹀敖**锛? 鏂囦欢杞浆锛坧et_ai.log 5MB脳5 + error.log + crash.log锛夛紝姣忓姛鑳芥ā鍧楃嫭绔?logger锛岀涓夋柟搴撻檷鍣?6. **HMAC 绛惧悕 + 鏃堕棿鎴抽槻閲嶆斁**锛歁CP WebSocket 閫氫俊浣跨敤 HMAC-SHA256 绛惧悕锛屄?0 绉掓椂闂存埑瀹瑰樊锛宍hmac.compare_digest` 甯搁噺鏃堕棿姣旇緝闃叉椂搴忔敾鍑?7. **涓婁笅鏂囬殧绂?*锛氫富瀵硅瘽銆佹繁搴︽悳绱€佸畾鏃朵换鍔°€佸瓙 Agent 鍚勮嚜缁存姢鐙珛 messages 鏁扮粍锛屼簰涓嶆薄鏌?8. **鍗?slot 妯″瀷璋冨害**锛歀M Studio `parallel=1`锛岄€氳繃 `chat_activity` 鍗忚皟涓诲璇濅笌瀹氭椂浠诲姟璧勬簮绔炰簤
9. **瀛愯繘绋嬮殧绂?*锛歁CP Server銆乥rowser-use runner銆乨ocument_parser銆丱fficeCLI銆乧c-haha 鍏ㄩ儴鐙珛瀛愯繘绋嬶紝宕╂簝涓嶅奖鍝嶄富杩涚▼
10. **SSE 棣栧抚绔嬪嵆鍙嶉**锛氭湰鍦?fallback 娴佸紡鍝嶅簲鍦ㄧ敓鎴愬櫒寮€澶寸珛鍗?yield 鐘舵€佸抚锛岄伩鍏嶇敤鎴峰湪妯″瀷棣?token 鐢熸垚鍓嶉暱鏃堕棿鏃犲搷搴?11. **Windows 瀛愯繘绋嬬獥鍙ｉ殣钘?*锛氭墍鏈?subprocess 璋冪敤鍦?Windows 涓嬩娇鐢?`STARTUPINFO` + `CREATE_NO_WINDOW` 閬垮厤寮瑰嚭榛戠獥
12. **HF 闀滃儚棰勮缃?*锛歸hisper_engine 鍜?embedding_helper 鍦?import 鍓嶈缃?`HF_ENDPOINT=https://hf-mirror.com`锛堝浗鍐呯敤鎴峰弸濂斤級
13. **浼橀泤闄嶇骇**锛氱郴缁熺洃鎺т緷璧栫己澶辨椂杩斿洖鍙敤閮ㄥ垎锛涜蹇嗘彁鍙栧け璐ユ椂鎶ュ憡闄嶇骇浣嗕笉褰卞搷瀵硅瘽锛涙枃妗ｈВ鏋愬绾?fallback

---

## 2. 鏁翠綋鏋舵瀯鍥?
### 2.1 杩涚▼鎷撴墤

```
鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?鈹?                      Windows 瀹㈡埛绔紙鐢ㄦ埛鏈哄櫒锛?                         鈹?鈹?                                                                        鈹?鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?  鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?  鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹?鈹? 鈹?PetFox       鈹?  鈹?Electron     鈹?  鈹?Python Backend (8001)    鈹? 鈹?鈹? 鈹?Launcher     鈹傗攢鈹€鈻垛攤 main.js      鈹傗攢鈹€鈻垛攤 FastAPI + uvicorn        鈹? 鈹?鈹? 鈹?(C++/Win32)  鈹?  鈹?(1998 lines) 鈹?  鈹?(2629 lines, 52+ routes) 鈹? 鈹?鈹? 鈹?(1343 lines) 鈹?  鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹€鈹€鈹?  鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹?鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?         鈹?                     鈹?                  鈹?鈹?        鈹?                 鈹?                     鈹?                  鈹?鈹?        鈹?                 鈻?                     鈻?                  鈹?鈹?        鈹?    鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?    鈹?鈹?        鈹?    鈹?Renderer Window    鈹? 鈹?MCP WS Client (617)    鈹?    鈹?鈹?        鈹?    鈹?Three.js + .bbmodel鈹? 鈹?HMAC + 閲嶈繛 + 蹇冭烦     鈹?    鈹?鈹?        鈹?    鈹?(832 lines)        鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?    鈹?鈹?        鈹?    鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?           鈹?                   鈹?鈹?        鈹?                                      鈹?                   鈹?鈹?        鈹?    鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?           鈹?                   鈹?鈹?        鈹?    鈹?Chat Window        鈹?           鈹?                   鈹?鈹?        鈹?    鈹?(chat.js 2522)     鈹傗梹鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?                   鈹?鈹?        鈹?    鈹?SSE 8+ 浜嬩欢        鈹?                                鈹?鈹?        鈹?    鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?                                鈹?鈹?        鈹?                                                            鈹?鈹?        鈹?    鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?   鈹?鈹?        鈹?    鈹?Desktop Action Server (瀛愯繘绋? JSON-RPC)        鈹?   鈹?鈹?        鈹?    鈹?34 MCP 宸ュ叿 (1022 lines)                        鈹?   鈹?鈹?        鈹?    鈹?鈹溾攢 screenshot / execute_action / execute_command鈹?   鈹?鈹?        鈹?    鈹?鈹溾攢 read_file / list_directory / create_file ... 鈹?   鈹?鈹?        鈹?    鈹?鈹溾攢 claude_create_session / claude_send_message..鈹?   鈹?鈹?        鈹?    鈹?鈹溾攢 browser_use_run_task / browser_use_quick_*   鈹?   鈹?鈹?        鈹?    鈹?鈹溾攢 search_music / play_music / stop_music ...   鈹?   鈹?鈹?        鈹?    鈹?鈹溾攢 parse_document / office_cli                  鈹?   鈹?鈹?        鈹?    鈹?鈹斺攢 openclaw_chat                                 鈹?   鈹?鈹?        鈹?    鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?   鈹?鈹?        鈹?                                                            鈹?鈹?        鈹?    鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?   鈹?鈹?        鈹?    鈹?ServerProxy (httpx 杩炴帴姹?+ 鏂矾鍣?+ 闄嶇骇)      鈹?   鈹?鈹?        鈹?    鈹?max_keepalive=20, max_connections=50            鈹?   鈹?鈹?        鈹?    鈹?鏂矾鍣? 5 娆″け璐?鈫?60s 鐔旀柇 鈫?鍗婂紑璇曟帰          鈹?   鈹?鈹?        鈹?    鈹?鍋ュ悍妫€鏌? 5s 缂撳瓨, 5s 瓒呮椂                      鈹?   鈹?鈹?        鈹?    鈹?鏈湴 fallback: 5 鍒嗛挓寮哄埗鏈湴                    鈹?   鈹?鈹?        鈹?    鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?   鈹?鈹?        鈹?                              鈹?                           鈹?鈹?        鈹?    鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?   鈹?                           鈹?鈹?        鈹?    鈹?Local LLM Fallback 鈹?   鈹?                           鈹?鈹?        鈹?    鈹?LM Studio 12345    鈹?   鈹?                           鈹?鈹?        鈹?    鈹?Qwen3 VL 4B        鈹?   鈹?                           鈹?鈹?        鈹?    鈹?ctx=128000, Q8_0   鈹?   鈹?                           鈹?鈹?        鈹?    鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?   鈹?                           鈹?鈹?        鈹?                              鈹?                           鈹?鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹尖攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹尖攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?          鈹?                              鈹?          鈹?HTTPS / SSE / WebSocket       鈹?          鈹?                              鈹?鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈻尖攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈻尖攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?鈹?                 Linux 鏈嶅姟鍣紙xx.xx.xx.xx:9000锛?                    鈹?鈹?                                                                      鈹?鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹?鈹? 鈹?FastAPI Main (555 lines, 14 璺敱鎸傝浇)                         鈹? 鈹?鈹? 鈹? 鈹溾攢 /chat        鈫?chat/router.py (1363, 6 endpoints)         鈹? 鈹?鈹? 鈹? 鈹溾攢 /mcp         鈫?mcp_proxy/router.py (1126, 23 tools)       鈹? 鈹?鈹? 鈹? 鈹溾攢 /memory      鈫?memory/ (7 endpoints)                      鈹? 鈹?鈹? 鈹? 鈹溾攢 /search      鈫?search/ (deep_search 1282 + searxng 567)   鈹? 鈹?鈹? 鈹? 鈹溾攢 /tasks       鈫?tasks/ (orchestrator 641 + scheduler)      鈹? 鈹?鈹? 鈹? 鈹溾攢 /sentinel    鈫?sentinel/router.py (361, 13 endpoints)     鈹? 鈹?鈹? 鈹? 鈹溾攢 /hybrid      鈫?hybrid/router.py (486, UI-TARS + 鏂囨。瑙ｆ瀽)  鈹? 鈹?鈹? 鈹? 鈹溾攢 /langgraph   鈫?langgraph/ (777 + 243 + 283)               鈹? 鈹?鈹? 鈹? 鈹溾攢 /visualization 鈫?visualization/ (580 + 115)               鈹? 鈹?鈹? 鈹? 鈹溾攢 /cloud_drive 鈫?cloud_drive/ (172 + 455)                   鈹? 鈹?鈹? 鈹? 鈹溾攢 /openclaw    鈫?openclaw/ (386 + 143)                      鈹? 鈹?鈹? 鈹? 鈹溾攢 /auth        鈫?api_key.py (68)                            鈹? 鈹?鈹? 鈹? 鈹溾攢 /stt         鈫?stt/ (181 + 105)                           鈹? 鈹?鈹? 鈹? 鈹溾攢 /tts         鈫?tts/ (208 + 170)                           鈹? 鈹?鈹? 鈹? 鈹溾攢 /prompts     鈫?prompts/                                   鈹? 鈹?鈹? 鈹? 鈹溾攢 /metrics     鈫?metrics/                                   鈹? 鈹?鈹? 鈹? 鈹溾攢 /monitor     鈫?monitoring/                                鈹? 鈹?鈹? 鈹? 鈹斺攢 APIKeyMiddleware (缁熶竴鏍￠獙 X-API-Key)                     鈹? 鈹?鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹?鈹?                                                                      鈹?鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹?鈹? 鈹?LM Studio 1234   鈹? 鈹?SearXNG 8888     鈹? 鈹?PostgreSQL 5432  鈹? 鈹?鈹? 鈹?qwen3.6@iq4_xs   鈹? 鈹?Bing/鐧惧害/Brave  鈹? 鈹?7 琛?            鈹? 鈹?鈹? 鈹?ctx=262144       鈹? 鈹?绂佺敤 sogou/360   鈹? 鈹?+ 鏂矾鍣?        鈹? 鈹?鈹? 鈹?ttl=6048800      鈹? 鈹?                 鈹? 鈹?                 鈹? 鈹?鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹?鈹?                                                                      鈹?鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹?鈹? 鈹?ChromaDB         鈹? 鈹?SQLite           鈹? 鈹?zstd-22          鈹? 鈹?鈹? 鈹?bge-m3, 1024 缁? 鈹? 鈹?LangGraph        鈹? 鈹?浜戠洏瀛樺偍         鈹? 鈹?鈹? 鈹?cosine 鐩镐技搴?   鈹? 鈹?妫€鏌ョ偣           鈹? 鈹?/root/cloud_drive鈹? 鈹?鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹?鈹?                                                                      鈹?鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹?鈹? 鈹?SENTINEL-OSINT (绔彛 8003-8008)                              鈹? 鈹?鈹? 鈹? 鈹溾攢 MCP Tool Server 8003 (8 OSINT 宸ュ叿)                      鈹? 鈹?鈹? 鈹? 鈹溾攢 Writer LLM 8005 (Qwen3-32B GPU)                          鈹? 鈹?鈹? 鈹? 鈹溾攢 Supervisor LLM 8006 (Qwen3-14B CPU)                      鈹? 鈹?鈹? 鈹? 鈹溾攢 Worker LLM 8007 (Qwen3-8B CPU)                           鈹? 鈹?鈹? 鈹? 鈹斺攢 VL LLM 8008 (Qwen3-VL-8B GPU)                            鈹? 鈹?鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹?鈹?                                                                      鈹?鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹?鈹? 鈹?dump-hub 8001    鈹? 鈹?Leaky 8002       鈹? 鈹?CompreFace 3300  鈹? 鈹?鈹? 鈹?娉勯湶搴撴煡璇?      鈹? 鈹?娉勯湶搴撴煡璇?      鈹? 鈹?浜鸿劯璇嗗埆         鈹? 鈹?鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹?鈹?                                                                      鈹?鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹?鈹? 鈹?Whisper 8100     鈹? 鈹?CLIP 8101        鈹? 鈹?SpiderFoot 5001  鈹? 鈹?鈹? 鈹?STT              鈹? 鈹?鍥惧儚宓屽叆         鈹? 鈹?OSINT 鑷姩鍖?    鈹? 鈹?鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹?鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?```

### 2.2 杩涚▼娓呭崟

#### 瀹㈡埛绔繘绋?
| 杩涚▼鍚?| 鍙墽琛?| 绔彛 | 鑱岃矗 |
|--------|--------|------|------|
| `DesktopPetLauncher.exe` | C++ 缂栬瘧浜х墿 | 鈥?| 鍗曞疄渚嬪惎鍔ㄥ櫒锛屾寜椤哄簭鎷夎捣鏈嶅姟 |
| `electron.exe` | Electron | 鈥?| 涓昏繘绋嬶紝绠＄悊 6 绫荤獥鍙?|
| `python.exe`锛堝悗绔級 | `legacy/backend/main.py` | 8001 | FastAPI 鍚庣 + MCP 瀹㈡埛绔?|
| `python.exe`锛圡CP 瀛愯繘绋嬶級 | `desktop_action_server.py` | stdin/stdout | JSON-RPC over stdio |
| `LM Studio.exe`锛堝彲閫夛級 | 绗笁鏂?| 12345 | 鏈湴 LLM 鎺ㄧ悊锛坒allback锛?|
| `go-music-dl.exe`锛堝彲閫夛級 | Go 缂栬瘧浜х墿 | 9090 | 闊充箰鎼滅储/涓嬭浇鍚庣 |
| `node.exe`锛圤penClaw锛屽彲閫夛級 | Node.js | 18789 | OpenClaw Gateway |
| `UE5`锛堝彲閫夛級 | Unreal Engine | 鈥?| 3D 娓叉煋锛堥珮淇濈湡妯″紡锛?|

#### 鏈嶅姟鍣ㄨ繘绋?
| 鏈嶅姟 | 绔彛 | 鑱岃矗 |
|------|------|------|
| FastAPI 涓诲悗绔?| 9000 | 鎵€鏈?HTTP API 鍏ュ彛 |
| LM Studio | 1234 | 鏈湴 LLM 鎺ㄧ悊锛坬wen3.6/ui-tars/qwythos锛?|
| SearXNG | 8888 | 鍏冩悳绱㈠紩鎿?|
| PostgreSQL | 5432 | 鎸佷箙鍖栵紙7 琛級 |
| ChromaDB | 鈥?| 鍚戦噺鏁版嵁搴擄紙宓屽叆寮忥級 |
| SQLite | 鈥?| LangGraph 妫€鏌ョ偣 |
| SENTINEL MCP Tool Server | 8003 | OSINT 宸ュ叿鏈嶅姟 |
| Writer LLM (vLLM) | 8005 | Qwen3-32B GPU |
| Supervisor LLM (vLLM) | 8006 | Qwen3-14B CPU |
| Worker LLM (vLLM) | 8007 | Qwen3-8B CPU |
| VL LLM (vLLM) | 8008 | Qwen3-VL-8B GPU |
| dump-hub | 8001 | 娉勯湶搴撴煡璇?|
| Leaky | 8002 | 娉勯湶搴撴煡璇?|
| CompreFace | 3300 | 浜鸿劯璇嗗埆 |
| Whisper | 8100 | STT 鏈嶅姟 |
| CLIP | 8101 | 鍥惧儚宓屽叆 |
| SpiderFoot | 5001 | OSINT 鑷姩鍖?|
| FlareSolverr | 8191 | Cloudflare 缁曡繃 |

### 2.3 鍗曞疄渚嬩繚鎶?
`launcher.cpp` 浣跨敤 Win32 `CreateMutexW(L"DesktopPetLauncherMutex")` 瀹炵幇鍗曞疄渚嬶細

- 绗竴娆″惎鍔細鑾峰彇浜掓枼閲忔垚鍔燂紝姝ｅ父杩涘叆 `StartAll()` 娴佺▼
- 绗簩娆″惎鍔細`GetLastError() == ERROR_ALREADY_EXISTS`锛屽悜宸叉湁绐楀彛鍙戦€?`WM_RESTART_ALL` 鑷畾涔夋秷鎭紙璁╁凡杩愯瀹炰緥閲嶅惎鎵€鏈夋湇鍔★級锛岃嚜韬珛鍗抽€€鍑?- `WM_RESTART_ALL` 澶勭悊锛氳皟鐢?`StopAll()` 鈫?`StartAll()`锛岀‘淇濆钩婊戦噸鍚笉涓㈣繘绋?
### 2.4 绔彛鍒嗛厤鎬昏琛?
| 绔彛 | 鏈嶅姟 | 鍗忚 | 閮ㄧ讲浣嶇疆 |
|------|------|------|---------|
| 8001 | 瀹㈡埛绔?Python 鍚庣 | HTTP/WS | 瀹㈡埛绔?|
| 8001 | dump-hub锛堟硠闇插簱锛?| HTTP | 鏈嶅姟鍣紙绔彛鍐茬獊锛屼絾鍒嗘満閮ㄧ讲锛?|
| 8002 | Leaky锛堟硠闇插簱锛?| HTTP | 鏈嶅姟鍣?|
| 8003 | SENTINEL MCP Tool Server | HTTP | 鏈嶅姟鍣?|
| 8005 | Writer LLM (Qwen3-32B) | HTTP | 鏈嶅姟鍣?|
| 8006 | Supervisor LLM (Qwen3-14B) | HTTP | 鏈嶅姟鍣?|
| 8007 | Worker LLM (Qwen3-8B) | HTTP | 鏈嶅姟鍣?|
| 8008 | VL LLM (Qwen3-VL-8B) | HTTP | 鏈嶅姟鍣?|
| 8100 | Whisper STT | HTTP | 鏈嶅姟鍣?|
| 8101 | CLIP 鍥惧儚宓屽叆 | HTTP | 鏈嶅姟鍣?|
| 8191 | FlareSolverr | HTTP | 鏈嶅姟鍣?|
| 8888 | SearXNG | HTTP | 鏈嶅姟鍣?|
| 9000 | FastAPI 涓诲悗绔?| HTTP/WS | 鏈嶅姟鍣?|
| 1234 | LM Studio (鏈嶅姟鍣? | HTTP | 鏈嶅姟鍣?|
| 12345 | LM Studio (瀹㈡埛绔?fallback) | HTTP | 瀹㈡埛绔?|
| 3300 | CompreFace | HTTP | 鏈嶅姟鍣?|
| 5001 | SpiderFoot | HTTP | 鏈嶅姟鍣?|
| 5432 | PostgreSQL | TCP | 鏈嶅姟鍣?|
| 6379 | Redis | TCP | 鏈嶅姟鍣?|
| 7687 | Neo4j | Bolt | 鏈嶅姟鍣?|
| 18789 | OpenClaw Gateway | HTTP/WS | 瀹㈡埛绔?|
| 9090 | Go 闊充箰鍚庣 | HTTP | 瀹㈡埛绔?|
| 9091 | Electron 鎾斁鎺у埗 | HTTP | 瀹㈡埛绔?|

### 2.5 鐩綍缁撴瀯鎬昏

```
pet_ai/
鈹溾攢鈹€ legacy/                          # 瀹㈡埛绔富鐩綍
鈹?  鈹溾攢鈹€ backend/                     # Python 鍚庣
鈹?  鈹?  鈹溾攢鈹€ main.py                  # 涓诲叆鍙ｏ紙2629 琛岋級
鈹?  鈹?  鈹溾攢鈹€ config.py                # 閰嶇疆锛?47 琛岋級
鈹?  鈹?  鈹溾攢鈹€ proxy.py                 # ServerProxy锛?20 琛岋級
鈹?  鈹?  鈹溾攢鈹€ ue_bridge.py             # UE5 妗ユ帴锛?06 琛岋級
鈹?  鈹?  鈹溾攢鈹€ mcp_ws_client.py         # MCP WS 瀹㈡埛绔紙617 琛岋級
鈹?  鈹?  鈹溾攢鈹€ openclaw_bridge.py       # OpenClaw 妗ユ帴锛?03 琛岋級
鈹?  鈹?  鈹溾攢鈹€ audio/                   # 闊抽褰曞埗/鎾斁
鈹?  鈹?  鈹溾攢鈹€ llm/                     # LLM 瀹㈡埛绔?鈹?  鈹?  鈹溾攢鈹€ mcp/                     # MCP 宸ュ叿
鈹?  鈹?  鈹溾攢鈹€ memory/                  # 璁板繂绯荤粺
鈹?  鈹?  鈹溾攢鈹€ metrics/                 # 鎸囨爣杩借釜
鈹?  鈹?  鈹溾攢鈹€ monitoring/              # 绯荤粺鐩戞帶
鈹?  鈹?  鈹溾攢鈹€ prompts/                 # 绯荤粺鎻愮ず璇?鈹?  鈹?  鈹溾攢鈹€ safety/                  # 瀹夊叏妗嗘灦
鈹?  鈹?  鈹溾攢鈹€ skill/                   # 鎶€鑳藉姞杞?鈹?  鈹?  鈹溾攢鈹€ stats/                   # 浠ｇ爜缁熻
鈹?  鈹?  鈹溾攢鈹€ storage/                 # 鍘嗗彶瀛樺偍
鈹?  鈹?  鈹溾攢鈹€ stt/                     # 璇煶璇嗗埆
鈹?  鈹?  鈹溾攢鈹€ tts/                     # 璇煶鍚堟垚
鈹?  鈹?  鈹溾攢鈹€ wake_word/               # 鍞ら啋璇?鈹?  鈹?  鈹斺攢鈹€ data/                    # 鏁版嵁鐩綍
鈹?  鈹溾攢鈹€ frontend/                    # 鍏变韩 UI 缁勪欢
鈹?  鈹溾攢鈹€ launcher/                    # C++ 鍚姩鍣?鈹?  鈹溾攢鈹€ new_studio/                  # 鎵╁睍杞欢闈㈡澘
鈹?  鈹溾攢鈹€ main.js                      # Electron 涓昏繘绋?鈹?  鈹溾攢鈹€ chat.js                      # 鑱婂ぉ UI
鈹?  鈹溾攢鈹€ renderer.js                  # Three.js 娓叉煋
鈹?  鈹溾攢鈹€ voice.js                     # 璇煶 UI
鈹?  鈹溾攢鈹€ settings.js                  # 璁剧疆 UI
鈹?  鈹溾攢鈹€ monitor.js                   # 鐩戞帶 UI
鈹?  鈹溾攢鈹€ intro.js                     # 浠嬬粛椤?鈹?  鈹溾攢鈹€ IDENTITY.md                  # 韬唤璁惧畾
鈹?  鈹溾攢鈹€ NOTES.md                     # 瑙勫垯绗旇
鈹?  鈹斺攢鈹€ skill/                       # 鎶€鑳芥枃浠?鈹溾攢鈹€ server/                          # 鏈嶅姟鍣ㄧ
鈹?  鈹溾攢鈹€ backend/                     # FastAPI 鍚庣
鈹?  鈹?  鈹溾攢鈹€ main.py                  # 涓诲叆鍙ｏ紙555 琛岋級
鈹?  鈹?  鈹溾攢鈹€ config.py                # 閰嶇疆锛?60 琛岋級
鈹?  鈹?  鈹溾攢鈹€ model_manager.py         # 妯″瀷绠＄悊锛?74 琛岋級
鈹?  鈹?  鈹溾攢鈹€ chat/                    # 瀵硅瘽璺敱
鈹?  鈹?  鈹溾攢鈹€ llm/                     # LLM 瀹㈡埛绔?鈹?  鈹?  鈹溾攢鈹€ mcp_proxy/               # MCP 浠ｇ悊
鈹?  鈹?  鈹溾攢鈹€ memory/                  # 璁板繂绯荤粺
鈹?  鈹?  鈹溾攢鈹€ search/                  # 鎼滅储绯荤粺
鈹?  鈹?  鈹溾攢鈹€ tasks/                   # 浠诲姟缂栨帓
鈹?  鈹?  鈹溾攢鈹€ storage/                 # PostgreSQL
鈹?  鈹?  鈹溾攢鈹€ safety/                  # 瀹夊叏妗嗘灦
鈹?  鈹?  鈹溾攢鈹€ sentinel/                # OSINT 绯荤粺
鈹?  鈹?  鈹溾攢鈹€ langgraph_integration/   # LangGraph
鈹?  鈹?  鈹溾攢鈹€ hybrid/                  # 娣峰悎鏋舵瀯
鈹?  鈹?  鈹溾攢鈹€ visualization/           # 鍙鍖?鈹?  鈹?  鈹溾攢鈹€ cloud_drive/             # 浜戠洏
鈹?  鈹?  鈹溾攢鈹€ openclaw/                # OpenClaw
鈹?  鈹?  鈹溾攢鈹€ auth/                    # 璁よ瘉
鈹?  鈹?  鈹溾攢鈹€ stt/                     # STT
鈹?  鈹?  鈹斺攢鈹€ tts/                     # TTS
鈹?  鈹斺攢鈹€ deploy/                      # 閮ㄧ讲鑴氭湰
鈹溾攢鈹€ 浠ｇ爜淇敼鏃ュ織/                     # 淇敼鏃ュ織
鈹斺攢鈹€ data/                            # 鍏ㄥ眬鏁版嵁
```

---

## 3. 瀹㈡埛绔惎鍔ㄥ櫒锛圕++锛?
### 3.1 姒傝堪

**鏂囦欢**锛歚legacy/launcher/launcher.cpp`锛?343 琛岋級
**缂栬瘧**锛歚legacy/launcher/build.ps1`锛圡SVC + resource.rc + logo.ico锛?**浜х墿**锛歚DesktopPetLauncher.exe`

C++ 鍚姩鍣ㄦ槸鏁翠釜妗岄潰瀹犵墿鐨勫叆鍙ｇ偣锛岃礋璐ｏ細

1. **鍗曞疄渚嬩繚鎶?*锛氶€氳繃 Win32 浜掓枼閲忕‘淇濆彧鏈変竴涓疄渚嬭繍琛?2. **鏈嶅姟鎸夊簭鍚姩**锛氭寜渚濊禆椤哄簭鎷夎捣 Electron銆丳ython 鍚庣銆丩M Studio锛堝彲閫夛級
3. **杩涘害绐楀彛**锛氬師鐢?Win32 杩涘害绐楀彛锛屾樉绀哄惎鍔ㄨ繘搴﹀拰褰撳墠姝ラ
4. **绯荤粺鎵樼洏**锛氬彸閿彍鍗曟彁渚涢€€鍑恒€侀噸鍚姛鑳?5. **浼橀泤鍏抽棴**锛氭寜 Ctrl+C 鎴栧叧闂墭鐩樻椂锛屾寜閫嗗簭鍋滄鎵€鏈夊瓙杩涚▼

### 3.2 涓昏瀹忎笌鍏ㄥ眬鍙橀噺

```cpp
#define WM_UPDATE_PROGRESS (WM_USER + 100)      // 杩涘害鏇存柊娑堟伅
#define WM_RESTART_ALL   (WM_USER + 101)        // 鍗曞疄渚嬮噸鍚秷鎭?#define MUTEX_NAME L"DesktopPetLauncherMutex"    // 鍗曞疄渚嬩簰鏂ラ噺鍚?
std::vector<ProcessInfo> g_processes;            // 宸插惎鍔ㄨ繘绋嬪垪琛?HANDLE g_hMutex = nullptr;                       // 鍗曞疄渚嬩簰鏂ラ噺
HWND g_hProgressWnd = nullptr;                   // 杩涘害绐楀彛鍙ユ焺
std::wstring g_launcherDir;                      // 鍚姩鍣ㄦ墍鍦ㄧ洰褰?```

### 3.3 `ProcessInfo` 缁撴瀯浣?
```cpp
struct ProcessInfo {
    std::wstring name;          // 鏈嶅姟鍚嶏紙濡?"Python Backend"锛?    std::wstring exePath;       // 鍙墽琛岃矾寰?    std::wstring args;          // 鍛戒护琛屽弬鏁?    std::wstring workDir;       // 宸ヤ綔鐩綍
    HANDLE hProcess = nullptr;  // 杩涚▼鍙ユ焺
    HANDLE hThread = nullptr;   // 涓荤嚎绋嬪彞鏌?    DWORD pid = 0;              // 杩涚▼ ID
    bool waitForExit = false;   // 鏄惁绛夊緟閫€鍑?};
```

### 3.4 鍚姩娴佺▼

```
WinMain
  鈫?CreateMutexW(MUTEX_NAME)
  鈹溾攢 ERROR_ALREADY_EXISTS 鈫?鍙戦€?WM_RESTART_ALL 鈫?閫€鍑?  鈹斺攢 鎴愬姛 鈫?缁х画
  鈫?鑾峰彇鍚姩鍣ㄧ洰褰曪紙GetModuleFileNameW锛?  鈫?娉ㄥ唽绐楀彛绫?ProgressWndClass
  鈫?鍒涘缓杩涘害绐楀彛锛圕reateWindowExW锛?  鈫?ShowWindow + UpdateWindow
  鈫?StartAll()  // 寮傛鍚姩鎵€鏈夋湇鍔?  鈫?娑堟伅寰幆锛圙etMessage / DispatchMessage锛?  鈫?WM_RESTART_ALL 鈫?StopAll() 鈫?StartAll()
WM_DESTROY 鈫?PostQuitMessage(0)
  鈫?StopAll()  // 娓呯悊鎵€鏈夊瓙杩涚▼
  鈫?ReleaseMutex(g_hMutex)
  鈫?閫€鍑?```

### 3.5 `StartAll()` 鏈嶅姟鍚姩椤哄簭

1. **Electron**锛歚electron.exe` + `main.js`锛堝伐浣滅洰褰曪細鍚姩鍣ㄧ洰褰曪級
2. **Python Backend**锛歚pythonw.exe` + `backend/main.py`锛堝伐浣滅洰褰曪細backend 鐩綍锛?3. **LM Studio**锛堝彲閫夛級锛氱敤鎴锋墜鍔ㄥ惎鍔ㄦ垨閫氳繃閰嶇疆鑷姩鎷夎捣

姣忎釜鏈嶅姟鍚姩鍚庯紝杩涘害绐楀彛鏇存柊杩涘害鏉″拰鐘舵€佹枃鏈細

```cpp
void UpdateProgress(int percent, const std::wstring& status) {
    if (g_hProgressWnd) {
        PostMessage(g_hProgressWnd, WM_UPDATE_PROGRESS, percent,
                    reinterpret_cast<LPARAM>(new std::wstring(status)));
    }
}
```

### 3.6 杩涘害绐楀彛杩囩▼鍑芥暟

杩涘害绐楀彛鏄竴涓師鐢?Win32 绐楀彛锛屽寘鍚細

- **杩涘害鏉?*锛歚msctls_progress32` 鎺т欢锛岃寖鍥?0-100
- **鐘舵€佹枃鏈?*锛氶潤鎬佹枃鏈帶浠讹紝鏄剧ず褰撳墠鍚姩椤?- **鍔ㄧ敾**锛欸DI+ 缁樺埗鐨勮摑鑹查瓟娉曢樀鍚姩鍔ㄧ敾锛堢箒澶嶇汗鐞?+ 绔嬩綋鏁堟灉 + 绮掑瓙锛?- **閫忔槑鑳屾櫙**锛歚SetWindowLongW(GWL_EXSTYLE, WS_EX_LAYERED)` + `UpdateLayeredWindow`

### 3.7 瀛愯繘绋嬪惎鍔ㄥ疄鐜?
```cpp
bool StartProcess(ProcessInfo& info) {
    STARTUPINFOW si = {};
    si.cb = sizeof(si);
    si.dwFlags = STARTF_USESHOWWINDOW;
    si.wShowWindow = SW_HIDE;  // 闅愯棌鎺у埗鍙扮獥鍙?
    PROCESS_INFORMATION pi = {};

    std::wstring cmdLine = info.exePath + L" " + info.args;

    BOOL ok = CreateProcessW(
        nullptr,
        const_cast<LPWSTR>(cmdLine.c_str()),
        nullptr, nullptr, FALSE,
        CREATE_NO_WINDOW,  // 涓嶅垱寤烘帶鍒跺彴
        nullptr,
        info.workDir.c_str(),
        &si, &pi
    );

    if (ok) {
        info.hProcess = pi.hProcess;
        info.hThread = pi.hThread;
        info.pid = pi.dwProcessId;
    }
    return ok;
}
```

### 3.8 浼橀泤鍏抽棴

```cpp
void StopAll() {
    // 閫嗗簭鍋滄
    for (auto it = g_processes.rbegin(); it != g_processes.rend(); ++it) {
        if (it->hProcess) {
            // 鍏堝皾璇曚紭闆呭叧闂紙PostThreadMessage WM_QUIT锛?            PostThreadMessageW(it->pid, WM_QUIT, 0, 0);
            // 绛夊緟 5 绉?            if (WaitForSingleObject(it->hProcess, 5000) != WAIT_OBJECT_0) {
                // 寮哄埗缁堟
                TerminateProcess(it->hProcess, 1);
            }
            CloseHandle(it->hProcess);
            CloseHandle(it->hThread);
        }
    }
    g_processes.clear();
}
```

### 3.9 绯荤粺鎵樼洏

鍚姩鍣ㄥ垱寤虹郴缁熸墭鐩樺浘鏍囷紝鍙抽敭鑿滃崟鍖呭惈锛?
- **鏄剧ず瀹犵墿**锛氭樉绀?闅愯棌 3D 娓叉煋绐楀彛
- **閲嶅惎鏈嶅姟**锛氳Е鍙?`WM_RESTART_ALL`
- **閫€鍑?*锛氬叧闂墍鏈夋湇鍔″苟閫€鍑?
```cpp
void CreateTrayIcon(HWND hWnd) {
    NOTIFYICONDATAW nid = {};
    nid.cbSize = sizeof(nid);
    nid.hWnd = hWnd;
    nid.uID = 1;
    nid.uFlags = NIF_ICON | NIF_MESSAGE | NIF_TIP;
    nid.uCallbackMessage = WM_TRAYICON;
    nid.hIcon = LoadIconW(g_hInstance, MAKEINTRESOURCEW(IDI_APPICON));
    wcscpy_s(nid.szTip, L"Crowl 妗岄潰瀹犵墿");
    Shell_NotifyIconW(NIM_ADD, &nid);
}
```

---

## 4. 瀹㈡埛绔?Electron 涓昏繘绋?
### 4.1 姒傝堪

**鏂囦欢**锛歚legacy/main.js`锛?998 琛岋級
**妗嗘灦**锛欵lectron
**鍏ュ彛**锛歚package.json` 鐨?`main` 瀛楁鎸囧悜 `main.js`

Electron 涓昏繘绋嬬鐞?6 绫荤獥鍙ｃ€佺郴缁熸墭鐩樸€両PC 閫氫俊銆乁E5 瀛愯繘绋嬶紙鍙€夛級鍜岄煶涔愭挱鏀炬帶鍒舵湇鍔°€?
### 4.2 绐楀彛绠＄悊

| 绐楀彛绫诲瀷 | 鏂囦欢 | 灏哄 | 閫忔槑 | 鐢ㄩ€?|
|---------|------|------|------|------|
| 涓绘覆鏌撶獥鍙?| `index.html` + `renderer.js` | 300脳400 | 鏄?| 3D 瀹犵墿瑙掕壊鏄剧ず |
| 鑱婂ぉ绐楀彛 | `chat.html` + `chat.js` | 1013脳900 | 鍚?| 瀵硅瘽鐣岄潰 |
| 璁剧疆绐楀彛 | `settings.html` + `settings.js` | 800脳600 | 鍚?| 搴旂敤璁剧疆 |
| 浠嬬粛绐楀彛 | `intro.html` + `intro.js` | 1200脳800 | 鍚?| 椤圭洰浠嬬粛 |
| 鐩戞帶绐楀彛 | `monitor.html` + `monitor.js` | 1000脳700 | 鍚?| 绯荤粺鐩戞帶 |
| 鎵╁睍闈㈡澘 | `extensions.html` | 1000脳700 | 鍚?| 鎵╁睍杞欢 |

### 4.3 绐楀彛鍒涘缓妯″紡

鎵€鏈夌獥鍙ｉ伒寰粺涓€鐨勫垱寤烘ā寮忥細

```javascript
function createChatWindow() {
    const win = new BrowserWindow({
        width: 1013,
        height: 900,
        show: false,           // 鍔犺浇瀹屾垚鍚庢墠鏄剧ず
        frame: false,          // 鏃犺竟妗嗭紙鑷畾涔夋爣棰樻爮锛?        transparent: false,    // 闈為€忔槑鑳屾櫙
        resizable: true,
        webPreferences: {
            nodeIntegration: false,
            contextIsolation: true,
            preload: path.join(__dirname, 'frontend', 'titlebar.js')
        }
    });

    win.loadFile('chat.html');
    win.once('ready-to-show', () => {
        win.show();
    });

    return win;
}
```

### 4.4 鑱婂ぉ绐楀彛鐗规畩琛屼负

鑱婂ぉ绐楀彛鍏抽棴鏃朵笉閿€姣侊紝鑰屾槸闅愯棌锛堜繚鎸?SSE 娴佹椿璺冿級锛?
```javascript
chatWindow.on('close', (e) => {
    e.preventDefault();
    chatWindow.hide();
});
```

杩欐牱鐢ㄦ埛閲嶆柊鎵撳紑鑱婂ぉ绐楀彛鏃讹紝鍙互鎭㈠涔嬪墠鐨?SSE 娴佽緭鍑恒€?
### 4.5 绯荤粺鎵樼洏

```javascript
function createTray() {
    const tray = new Tray(path.join(__dirname, 'logo.ico'));
    const contextMenu = Menu.buildFromTemplate([
        { label: '鏄剧ず瀹犵墿', click: () => mainWindow.show() },
        { label: '鑱婂ぉ', click: () => chatWindow.show() },
        { label: '璁剧疆', click: () => settingsWindow.show() },
        { label: '鐩戞帶', click: () => monitorWindow.show() },
        { type: 'separator' },
        { label: '閫€鍑?, click: () => app.quit() }
    ]);
    tray.setContextMenu(contextMenu);
    tray.setToolTip('Crowl 妗岄潰瀹犵墿');
}
```

`createTray()` 鍑芥暟浣嶄簬 `if/else` 鍒嗘敮澶栭儴锛岀‘淇濆湪瀹犵墿妯″紡鍜岀嫭绔嬫ā寮忎笅閮藉垱寤虹郴缁熸墭鐩樸€?
### 4.6 IPC 閫氫俊

Electron 涓昏繘绋嬮€氳繃 `ipcMain` 澶勭悊鏉ヨ嚜娓叉煋杩涚▼鐨勬秷鎭細

| 閫氶亾 | 鏂瑰悜 | 鐢ㄩ€?|
|------|------|------|
| `window-close` | 娓叉煋鈫掍富 | 鍏抽棴绐楀彛锛堟挱鏀鹃煶鏁堝悗锛?|
| `window-minimize` | 娓叉煋鈫掍富 | 鏈€灏忓寲绐楀彛 |
| `window-maximize` | 娓叉煋鈫掍富 | 鏈€澶у寲/杩樺師绐楀彛 |
| `open-external` | 娓叉煋鈫掍富 | 鎵撳紑澶栭儴閾炬帴 |
| `show-chat` | 娓叉煋鈫掍富 | 鏄剧ず鑱婂ぉ绐楀彛 |
| `hide-chat` | 娓叉煋鈫掍富 | 闅愯棌鑱婂ぉ绐楀彛 |
| `play-click-sound` | 娓叉煋鈫掍富 | 鎾斁鎸夐挳鐐瑰嚮闊虫晥 |
| `music-control` | 娓叉煋鈫掍富 | 闊充箰鎾斁鎺у埗 |

### 4.7 鐐瑰嚮闊虫晥

鎸夐挳鐐瑰嚮闊虫晥鏃犲欢杩熸挱鏀撅紝閫氳繃棰勫姞杞藉疄鐜帮細

```javascript
// 棰勫姞杞介煶鏁?const clickSound = new Audio(path.join(__dirname, 'assets', 'click_button.ogg'));

ipcMain.on('play-click-sound', () => {
    clickSound.currentTime = 0;
    clickSound.play();
});
```

闊虫晥瑙勫垯锛?- 鎸変笅鎾斁涓€娆?- 閲婃斁鎾斁涓€娆?- 濡傛灉闂撮殧 <0.5s锛屽彧鎾斁鎸変笅鏃剁殑闊虫晥

### 4.8 闊充箰鎾斁鎺у埗鏈嶅姟

Electron 涓昏繘绋嬪湪绔彛 9091 鍚姩 HTTP 鏈嶅姟锛屾帴鏀堕煶涔愭挱鏀炬帶鍒惰姹傚苟杞彂鍒?HTML5 Audio锛?
```javascript
const MUSIC_CONTROL_PORT = 9091;

function startMusicControlServer() {
    const server = http.createServer((req, res) => {
        // 澶勭悊 /play, /stop, /pause, /resume, /seek, /next, /prev 绛夎姹?        // 杞彂鍒伴煶涔愪腑蹇冪獥鍙ｇ殑 HTML5 Audio
    });
    server.listen(MUSIC_CONTROL_PORT);
}
```

### 4.9 UE5 瀛愯繘绋嬬鐞嗭紙鍙€夛級

褰撻厤缃惎鐢?UE5 鏃讹紝Electron 涓昏繘绋嬭礋璐ｅ惎鍔ㄥ拰绠＄悊 UE5 瀛愯繘绋嬶細

```javascript
function startUE5() {
    const ue5Path = config.server.ue5_exe_path;
    if (fs.existsSync(ue5Path)) {
        ue5Process = spawn(ue5Path, [], {
            cwd: path.dirname(ue5Path)
        });
        ue5Process.on('exit', (code) => {
            console.log(`UE5 杩涚▼閫€鍑? ${code}`);
        });
    }
}
```

### 4.10 绐楀彛鍏抽棴闊虫晥

绐楀彛鍏抽棴鏃舵挱鏀鹃煶鏁堬細

```javascript
ipcMain.on('window-close', (event) => {
    const win = BrowserWindow.fromWebContents(event.sender);
    if (win) {
        playWindowCloseSound();
        if (win === chatWindow) {
            win.hide();  // 鑱婂ぉ绐楀彛闅愯棌
        } else {
            win.close();
        }
    }
});
```

---

## 5. 瀹㈡埛绔墠绔?UI

### 5.1 鍏变韩 UI 缁勪欢

**鏂囦欢**锛歚legacy/frontend/crowl-ui.js`锛?13 琛岋級+ `legacy/frontend/crowl-ui.css`

鎵€鏈夎蒋浠跺伐鍏蜂娇鐢ㄥ叡浜?UI 缁勪欢锛岀‘淇濋鏍肩粺涓€锛堟祬钃濈櫧鏋佺畝绉戞妧椋庯級锛?
- **Toast 閫氱煡**锛歚crowlToast(message, type)` 鈥?闈為樆濉為€氱煡
- **妯℃€佸璇濇**锛歚crowlConfirm(options)` 鈥?鏇夸唬鍘熺敓 `confirm`
- **鍔犺浇閬僵**锛歚crowlLoading.show()` / `crowlLoading.hide()`
- **甯姪闈㈡澘**锛歚crowlHelp.show(content)`
- **閿洏蹇嵎閿?*锛氱粺涓€娉ㄥ唽鍜岀鐞?- **鐘舵€佹爮**锛氬簳閮ㄧ姸鎬佷俊鎭?- **localStorage 鎸佷箙鍖?*锛氱粺涓€灏佽
- **鎷栨斁鏀寔**锛氭枃浠舵嫋鏀句笂浼?- **鍙抽敭鑿滃崟**锛氳嚜瀹氫箟涓婁笅鏂囪彍鍗?
璁捐鍙傛暟锛?- 涓昏壊璋冿細`#3B82F6`锛堟祬钃濓級
- 杈呰壊锛歚#D4EAFE`锛堟贰钃濓級
- 鑳屾櫙鍏夋檿锛歚radial-gradient`
- 鎸夐挳鎵厜锛歚::after` 浼厓绱犲姩鐢?- 鍗＄墖鐜荤拑鎷熸€侊細`backdrop-filter: blur(10px)`
- 缁熶竴鍦嗚锛歚8px`
- 缁熶竴闃村奖锛歚0 2px 8px rgba(0,0,0,0.08)`

### 5.2 鑷畾涔夋爣棰樻爮

**鏂囦欢**锛歚legacy/frontend/titlebar.js`锛?58 琛岋級+ `legacy/frontend/titlebar.css`

鎵€鏈夌獥鍙ｄ娇鐢ㄦ棤杈规璁捐锛岄€氳繃鑷畾涔夋爣棰樻爮瀹炵幇绐楀彛鎺у埗锛?
- 鏈€灏忓寲鎸夐挳
- 鏈€澶у寲/杩樺師鎸夐挳
- 鍏抽棴鎸夐挳
- 鎷栨嫿鍖哄煙
- 鍙屽嚮鏍囬鏍忔渶澶у寲/杩樺師

### 5.3 鑱婂ぉ鐣岄潰锛坈hat.js锛?
**鏂囦欢**锛歚legacy/chat.js`锛?522 琛岋級

鑱婂ぉ鐣岄潰鏄墠绔渶澶嶆潅鐨勯儴鍒嗭紝鏀寔锛?
- **SSE 娴佸紡鎺ユ敹**锛?+ 绉嶄簨浠剁被鍨?- **澶氭ā鎬佽緭鍏?*锛氭枃鏈?+ 鍥剧墖锛堟渶澶?5 寮?/ 鍗曞紶 4MB锛?- **鎬濊€冭繃绋嬪睍绀?*锛歚<think>` 鏍囩鍐呭瀹炴椂鏄剧ず
- **宸ュ叿璋冪敤灞曠ず**锛氬彲鎶樺彔鐨勫伐鍏疯皟鐢ㄨ繃绋嬶紝鍚繘搴︽潯
- **Markdown 娓叉煋**锛氭敮鎸佷唬鐮侀珮浜€佽〃鏍笺€佸垪琛ㄧ瓑
- **鏃堕棿绾垮睍绀?*锛氭寜鏃堕棿椤哄簭灞曠ず鎬濊€冣啋宸ュ叿鈫掑洖澶?- **MCP 鐘舵€佹寚绀?*锛氬伐鍏疯皟鐢ㄦ椂缁跨伅鍛煎惛鍔ㄧ敾
- **鑷姩婊氬姩鎺у埗**锛氱敤鎴峰悜涓婃粴鍔ㄦ椂绂佹鑷姩婊氬姩鍒板簳閮?- **鏈湴 fallback 鎻愮ず**锛氱伆鑹插皬瀛楁樉绀洪檷绾х姸鎬?- **瀹氭椂浠诲姟鎻愰啋**锛氱伆鑹插皬瀛楃郴缁熸彁绀烘柟寮?- **瀛愪簨浠跺祵濂楀睍绀?*锛歞eep_search / claude_code 鐨勫瓙浜嬩欢鎶樺彔灞曠ず

#### 5.3.1 SSE 浜嬩欢绫诲瀷

| 浜嬩欢瀛楁 | 绫诲瀷 | 灞曠ず鏂瑰紡 |
|---------|------|---------|
| `status` | 鐘舵€佷簨浠?| 鐏拌壊灏忓瓧锛堝"鏈湴 fallback"锛?|
| `thinking_chunk` | 鎬濊€冩祦鐗囨 | 杩藉姞鍒版€濊€冨潡锛堣繃绋嬪尯锛岄粯璁ゆ姌鍙狅級 |
| `reply_chunk` | 鍥炲娴佺墖娈?| 杩藉姞鍒板洖澶嶅尯 |
| `thinking` | 瀹屾暣鎬濊€?| 鏇挎崲鎬濊€冨潡鍐呭 |
| `tool_calling` | 宸ュ叿璋冪敤寮€濮?| 宸ュ叿璋冪敤鍧楋紙鍙姌鍙狅級 |
| `tool_result` | 宸ュ叿璋冪敤缁撴灉 | 鏇存柊宸ュ叿璋冪敤鍧?|
| `sub_event` | 瀛愪簨浠?| 宓屽灞曠ず锛坉eep_search/claude_code锛?|
| `reply` | 瀹屾暣鍥炲 | 鏈€缁堝洖澶嶅尯 |
| `done` | 瀹屾垚 | 鍏抽棴鍔犺浇鐘舵€?|
| `error` | 閿欒 | 閿欒鎻愮ず |

#### 5.3.2 娑堟伅鍙戦€佹祦绋?
```javascript
async function sendMessage() {
    const message = inputEl.value.trim();
    const images = getSelectedImages();

    // 娣诲姞鐢ㄦ埛娑堟伅鍒扮晫闈?    addUserMessage(message, images);

    // 鍒涘缓 bot 娑堟伅瀹瑰櫒锛堝惈杩囩▼鍖哄拰鍥炲鍖猴級
    const el = createBotMessageElement();

    // 鍙戦€?SSE 璇锋眰
    const response = await fetch('/chat/action', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-Device-Id': 'default-device'
        },
        body: JSON.stringify({
            message: message,
            images: images,
            enable_tools: true,
            timestamp: formatLocalTimestamp()
        })
    });

    // 澶勭悊 SSE 娴?    const reader = response.body.getReader();
    // ... 閫愯瑙ｆ瀽 data: JSON
}
```

#### 5.3.3 鑷姩婊氬姩鎺у埗

```javascript
let autoScroll = true;

messagesEl.addEventListener('scroll', () => {
    const isAtBottom = messagesEl.scrollHeight - messagesEl.scrollTop - messagesEl.clientHeight < 50;
    autoScroll = isAtBottom;
});

function scrollToBottom() {
    if (autoScroll) {
        messagesEl.scrollTop = messagesEl.scrollHeight;
    }
}
```

#### 5.3.4 宸ュ叿璋冪敤灞曠ず

宸ュ叿璋冪敤榛樿鎶樺彔锛屽睍寮€鏃舵樉绀鸿繘搴︽潯鍜屽熀鏈俊鎭細

```javascript
function appendTimelineBlock(container, type) {
    const block = document.createElement('div');
    block.className = `tl-block tl-${type}`;
    block.innerHTML = `
        <div class="tl-header" onclick="this.parentElement.classList.toggle('expanded')">
            <span class="tl-icon">${getIcon(type)}</span>
            <span class="tl-title">${getTitle(type)}</span>
            <span class="tl-toggle">鈻?/span>
        </div>
        <div class="tl-body"></div>
    `;
    container.appendChild(block);
    return block;
}
```

### 5.4 3D 娓叉煋锛坮enderer.js锛?
**鏂囦欢**锛歚legacy/renderer.js`锛?32 琛岋級
**妗嗘灦**锛歍hree.js
**妯″瀷**锛欱lockbench `.bbmodel` 鏍煎紡

娓叉煋鍣ㄨ礋璐ｏ細

- 鍔犺浇 `.bbmodel` 妯″瀷鏂囦欢
- 鎾斁 12 绉嶅姩浣滃姩鐢?- 鏄剧ず 8 绉嶈〃鎯?- 鍝嶅簲鍏夌収鍙樺寲
- 澶勭悊榧犳爣浜や簰锛堟嫋鎷界Щ鍔級
- WebSocket 杩炴帴鍚庣鎺ユ敹鐘舵€佹洿鏂?
#### 5.4.1 鏀寔鐨勫姩浣?
```javascript
const ACTIONS = [
    'wave', 'nod', 'shake_head', 'shrug', 'clap', 'bow',
    'jump', 'tilt_head', 'stretch', 'angry_stomp', 'shy_cover', 'think_pose'
];
```

#### 5.4.2 鏀寔鐨勮〃鎯?
```javascript
const EXPRESSIONS = [
    'idle', 'happy', 'sad', 'angry', 'shy', 'thinking', 'sleeping', 'excited'
];
```

#### 5.4.3 WebSocket 杩炴帴

```javascript
const ws = new WebSocket('ws://127.0.0.1:8001/ws/ue');

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    if (data.type === 'action') {
        playAction(data.action);
    } else if (data.type === 'expression') {
        setExpression(data.expression);
    } else if (data.type === 'state_update') {
        updateState(data.state);
    }
};
```

### 5.5 椤圭洰浠嬬粛椤碉紙intro.js锛?
**鏂囦欢**锛歚legacy/intro.js`锛?002 琛岋級

椤圭洰浠嬬粛椤典娇鐢?Treemap 鍙鍖栧睍绀轰唬鐮佺粺璁★細

- 浠?`/stats/code` 鑾峰彇缁熻鏁版嵁
- D3.js Treemap 甯冨眬
- 鎸夌洰褰曞眰绾у睍寮€/鎶樺彔
- 鏄剧ず鏂囦欢琛屾暟銆佽瑷€銆佸鏉傚害
- 鏀寔鎼滅储杩囨护

### 5.6 璁剧疆闈㈡澘锛坰ettings.js锛?
**鏂囦欢**锛歚legacy/settings.js`锛?45 琛岋級

璁剧疆闈㈡澘鎻愪緵锛?
- 鏈嶅姟鍣ㄥ湴鍧€閰嶇疆
- 妯″瀷閫夋嫨
- UE5 寮€鍏?- 鍞ら啋璇嶅紑鍏?- 璁板繂绯荤粺寮€鍏?- 鍚庣鐘舵€佹鏌?- 鎻愮ず璇嶉噸杞?
### 5.7 璇煶鐣岄潰锛坴oice.js锛?
**鏂囦欢**锛歚legacy/voice.js`锛?00 琛岋級

璇煶鐣岄潰鎻愪緵锛?
- 鍞ら啋璇嶇姸鎬佹樉绀?- 褰曢煶娉㈠舰鍔ㄧ敾
- 璇煶杈撳叆鎸夐挳
- TTS 鎾斁鎺у埗
- 鍥炲０鎶戝埗鎸囩ず

### 5.8 绯荤粺鐩戞帶锛坢onitor.js锛?
**鏂囦欢**锛歚legacy/monitor.js`锛?65 琛岋級

鐩戞帶鐣岄潰灞曠ず锛?
- CPU 浣跨敤鐜囷紙绯荤粺 + 鍚庣 + 鍓嶇杩涚▼锛?- GPU 浣跨敤鐜囥€佹樉瀛樸€佹俯搴?- 鍐呭瓨浣跨敤
- 纾佺洏 IO
- 缃戠粶 IO
- 浠诲姟杩借釜
- 杩蜂綘瓒嬪娍鍥?
### 5.9 鎵╁睍杞欢闈㈡澘锛坋xtensions.html锛?
鎵╁睍闈㈡澘鍖呭惈 7 涓垎绫伙細

1. **鍐呯疆搴旂敤**锛氱綉鐩樸€侀煶涔愪腑蹇冪瓑
2. **寮€鍙戝伐鍏?*锛氫唬鐮佺紪杈戝櫒銆丆laude Code 绛?3. **3D / CAD**锛欳AD 宸ュ叿銆佹ā鍨嬫煡鐪嬪櫒绛?4. **澶氬獟浣?*锛氳棰戞挱鏀惧櫒銆佸浘鐗囩紪杈戝櫒绛?5. **鏁版嵁澶勭悊**锛氭枃妗ｈВ鏋愩€佷唬鐮佺粺璁＄瓑
6. **缃戠粶 / AI**锛氭悳绱㈠紩鎿庛€丄I 鍔╂墜绛?7. **绯荤粺宸ュ叿**锛氱郴缁熺洃鎺с€佹枃浠剁鐞嗙瓑

鎼滅储鏀寔澶氬叧閿瘝 AND 鍖归厤锛堢┖鏍煎垎闅旓級锛屽尮閰嶆樉绀哄悕绉般€佸叧閿瘝绱㈠紩鍜屾弿杩般€?
### 5.10 鐐瑰嚮闊虫晥锛坈lick-sound.js锛?
**鏂囦欢**锛歚legacy/click-sound.js`

鎵€鏈変氦浜掑厓绱狅紙鍖呮嫭鍙抽敭鑿滃崟銆丮CP 璇︽儏椤点€佽嚜瀹氫箟鍙偣鍑?div锛夐兘鏈夌偣鍑婚煶鏁堬細

```javascript
document.addEventListener('click', (e) => {
    const target = e.target.closest('button, .clickable, [data-clickable]');
    if (target) {
        playClickSound();
    }
}, true);  // 鎹曡幏闃舵锛岀‘淇濇棤寤惰繜
```

---

## 6. 瀹㈡埛绔悗绔牳蹇?
### 6.1 姒傝堪

**鏂囦欢**锛歚legacy/backend/main.py`锛?629 琛岋級
**妗嗘灦**锛欶astAPI + uvicorn
**鐗堟湰**锛?.0.0锛堢簿绠€鐗堬級
**鐩戝惉**锛歚127.0.0.1:8001`

瀹㈡埛绔悗绔槸鏁翠釜妗岄潰瀹犵墿鐨勬牳蹇冭皟搴︿腑蹇冿紝閲囩敤绮剧畝鏋舵瀯锛氫唬鐞?+ 鏈湴 MCP 宸ュ叿 + 鏈湴闊抽/鍞ら啋璇?+ 3D WebSocket 妗ユ帴 + 瀹夊叏妗嗘灦銆傛墍鏈?LLM/璁板繂/STT/TTS/鎼滅储/鐩戞帶绛夐噸璁＄畻璇锋眰閫氳繃 `ServerProxy` 杞彂鍒拌繙绋嬫湇鍔″櫒锛涙湰鍦颁粎淇濈暀蹇呴』鍦ㄦ湰鏈鸿繍琛岀殑鑳藉姏銆?
### 6.2 搴旂敤鍒濆鍖?
```python
app = FastAPI(
    title="妗岄潰瀹犵墿 AI 瀹㈡埛绔悗绔紙绮剧畝鐗堬級",
    description="浠ｇ悊 + 鏈湴 MCP 宸ュ叿 + 鏈湴闊抽/鍞ら啋璇?+ 3D WebSocket 妗ユ帴",
    version="2.0.0"
)

# CORS 涓棿浠?app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# GZip 鍘嬬缉涓棿浠?app.add_middleware(GZipMiddleware, minimum_size=1024)
```

### 6.3 鍏煎鎬у皝瑁呭嚱鏁?
淇濈暀鏃у嚱鏁板紡 API锛岃鏃х増鍞ら啋璇嶆祦绋嬫棤闇€鏀瑰姩锛?
```python
async def broadcast_to_ue():
    await ue_bridge.broadcast_state()

async def set_ue_expression(expression: str):
    await ue_bridge.broadcast_expression(expression)

async def set_ue_speaking(speaking: bool):
    await ue_bridge.broadcast_speaking(speaking)

async def set_ue_action(action: str):
    await ue_bridge.broadcast_action(action)
```

### 6.4 宸ュ叿璋冪敤缁熻锛圱oolCallStats锛?
```python
class ToolCallStats:
    """宸ュ叿璋冪敤缁熻锛氳褰曟瘡涓伐鍏风殑璋冪敤娆℃暟銆佹渶杩戣皟鐢ㄦ椂闂淬€佸钩鍧囪€楁椂銆佹渶杩戠粨鏋滄憳瑕?""

    def __init__(self):
        self._stats: Dict[str, Dict[str, Any]] = {}
        self._total_calls = 0
        self._started_at = time.time()

    def record_start(self, name: str):
        """璁板綍宸ュ叿璋冪敤寮€濮嬶紝杩斿洖 token"""
        if name not in self._stats:
            self._stats[name] = {
                "count": 0,
                "last_called": 0.0,
                "last_duration_ms": 0.0,
                "last_result_summary": "",
                "total_duration_ms": 0.0,
                "errors": 0,
            }
        return {"name": name, "start": time.time()}

    def record_end(self, token: dict, result: Any = None, error: bool = False):
        """璁板綍宸ュ叿璋冪敤缁撴潫锛岃绠楄€楁椂骞朵繚瀛樼粨鏋滄憳瑕?""
        name = token["name"]
        duration = (time.time() - token["start"]) * 1000.0
        # ... 鏇存柊缁熻
```

缁熻淇℃伅閫氳繃 `/health/mcp` 绔偣鏆撮湶锛屽墠绔?MCP 璇︽儏寮圭獥鏄剧ず璋冪敤棰戠巼缁熻锛堟€昏皟鐢ㄦ暟銆佸钩鍧囪€楁椂銆佹渶杩戣€楁椂銆侀敊璇暟銆佹渶杩戣皟鐢ㄦ椂闂达級鍜屾渶杩戠粨鏋滄憳瑕併€?
### 6.5 鍚姩浜嬩欢

```python
@app.on_event("startup")
async def startup_event():
    logger.info("=" * 60)
    logger.info("[STARTUP] 妗岄潰瀹犵墿 AI 瀹㈡埛绔悗绔惎鍔ㄤ腑锛堢簿绠€鐗堬級")
    logger.info(f"[STARTUP] 鐩戝惉: {config.host}:{config.port}")
    logger.info(f"[STARTUP] 鏈嶅姟鍣? {config.server.url}")
    logger.info(f"[STARTUP] 璁惧 ID: {config.server.device_id}")
    logger.info("=" * 60)

    app.state.mcp = None
    app.state.tools = []

    # 1. 鍚庡彴鍒濆鍖?MCP Client锛堟寚鏁伴€€閬块噸璇曪級
    asyncio.create_task(_init_mcp_client())

    # 2. 鍚庡彴妫€鏌ユ湇鍔″櫒鍙揪鎬э紙寤惰繜 2 绉掞級
    asyncio.create_task(_check_server_health_background())

    # 3. 鍚庡彴鑷姩鍚屾鎻愮ず璇嶅埌鏈嶅姟鍣紙寤惰繜 5 绉掞級
    asyncio.create_task(_auto_sync_prompts_to_server())

    # 4. 鍚姩 MCP WebSocket 瀹㈡埛绔?    await start_mcp_ws_client()

    # 5. 棰勫垵濮嬪寲鏈湴 LLM 瀹㈡埛绔紙寤惰繜 3 绉掞級
    asyncio.create_task(_preinit_local_llm_client())
```

### 6.6 MCP Client 鍚庡彴鍒濆鍖?
```python
async def _init_mcp_client(retry_count: int = 0):
    """鍦ㄥ悗鍙板垵濮嬪寲 MCP Client锛岄伩鍏嶉樆濉?FastAPI 鍚姩鐩戝惉绔彛

    鑻ュ垵濮嬪寲澶辫触锛屼細鎸夋寚鏁伴€€閬块噸璇曪紙鏈€澶?5 娆★級銆?    """
    logger.info(f"姝ｅ湪鍚庡彴棰勫惎鍔?MCP Client (灏濊瘯 {retry_count + 1}/5)...")
    try:
        mcp = await asyncio.wait_for(asyncio.to_thread(get_mcp_client), timeout=130.0)
        tools = await asyncio.wait_for(asyncio.to_thread(mcp.get_tools), timeout=130.0)
        app.state.mcp = mcp
        app.state.tools = tools
        logger.info(f"MCP Client 宸插父椹伙紝鍏?{len(tools)} 涓伐鍏?)
        degradation_manager.report_recovery("MCP")
    except Exception as e:
        logger.error(f"MCP Client 鍚姩澶辫触 (灏濊瘯 {retry_count + 1}/5): {type(e).__name__}: {str(e)}")
        app.state.mcp = None
        app.state.tools = []
        if retry_count == 0:
            degradation_manager.report_degradation(
                "MCP",
                DegradationLevel.DEGRADED,
                f"MCP 妗岄潰鎿嶄綔鏈嶅姟鍒濆鍖栧け璐? {type(e).__name__}: {e}",
                "闄嶇骇涓烘櫘閫氬璇濇ā寮忥紝鏃犳硶鎵ц妗岄潰鎿嶄綔銆佹埅鍥俱€佹枃浠舵搷浣滅瓑宸ュ叿",
            )
        if retry_count < 4:
            delay = min(30 * (2 ** retry_count), 120)  # 30/60/120/120/120 绉?            logger.warning(f"{delay} 绉掑悗閲嶈瘯 MCP 鍒濆鍖?..")
            await asyncio.sleep(delay)
            asyncio.create_task(_init_mcp_client(retry_count + 1))
```

### 6.7 鑷姩鍚屾鎻愮ず璇嶅埌鏈嶅姟鍣?
```python
async def _auto_sync_prompts_to_server():
    """鍚姩鏃惰嚜鍔ㄥ悓姝ユ湰鍦版彁绀鸿瘝鍒版湇鍔″櫒

    璇诲彇鏈湴 IDENTITY.md銆丯OTES.md銆乻kill/*.md锛?    POST 鍒版湇鍔″櫒 /prompts/skills/sync 绔偣锛岀‘淇濇湇鍔″櫒濮嬬粓浣跨敤鏈€鏂版彁绀鸿瘝銆?    """
    await asyncio.sleep(5)
    # 璇诲彇 IDENTITY.md / NOTES.md / skill/*.md
    # POST 鍒版湇鍔″櫒 /prompts/skills/sync
```

### 6.8 鏈湴 LLM Fallback

褰撹繙绋嬫湇鍔″櫒涓嶅彲杈炬椂锛岃嚜鍔ㄥ垏鎹㈠埌鏈湴 LM Studio锛?
```python
async def _get_local_llm_client():
    """鍙屾閿佸欢杩熷垵濮嬪寲鏈湴 LLM 瀹㈡埛绔?""
    global _local_llm_client, _local_llm_lock
    if _local_llm_client is None:
        async with _local_llm_lock:
            if _local_llm_client is None:
                _local_llm_client = await asyncio.to_thread(_create_local_llm)
    return _local_llm_client

def _force_local_backend(client):
    """寮哄埗鏈湴鍚庣 5 鍒嗛挓锛岄伩鍏?fallback 鏈熼棿鍙嶅鎺㈡祴杩滅▼"""
    client._force_local_until = time.time() + 300  # 300 绉?= 5 鍒嗛挓
```

### 6.9 SSE 棣栧抚绔嬪嵆鍙嶉

鏈湴 fallback 娴佸紡鍝嶅簲鍦ㄧ敓鎴愬櫒寮€澶寸珛鍗?yield 鐘舵€佸抚锛?
```python
async def _local_chat_stream_fallback(request: Request) -> StreamingResponse:
    body = await request.json()
    user_message = body.get("message", "")
    client = await _get_local_llm_client()
    _force_local_backend(client)

    async def event_generator():
        # 绔嬪嵆鍙戦€侀甯э紝璁╁墠绔珛鍒绘敹鍒?HTTP headers 涓?宸插洖閫€鏈湴"鍙嶉
        yield _sse({"status": "local_fallback", "message": "杩滅▼鏈嶅姟鍣ㄤ笉鍙揪锛屽凡鍒囨崲鑷虫湰鍦版ā鍨嬶紝姝ｅ湪鎬濊€冧腑..."})
        try:
            sync_gen = client.chat_stream(user_message)
            async for event in _to_async_iter(sync_gen):
                # yield thinking_chunk / reply_chunk
                ...
            yield _sse({"done": True, "local_fallback": True})
        except Exception as e:
            yield _sse({"error": f"鏈湴妯″瀷璋冪敤澶辫触: {type(e).__name__}: {str(e)[:200]}"})

    return StreamingResponse(event_generator(), media_type="text/event-stream", headers={...})
```

### 6.10 浠ｇ悊杞彂鍑芥暟

```python
async def _proxy_forward(method, server_path, request, timeout=30.0, pass_query=True, local_fallback=None):
    """閫氱敤 HTTP 杞彂锛屾敮鎸?JSON/鍘熷瀛楄妭銆佽嚜鍔ㄩ€忎紶 Content-Type"""
    proxy = await get_server_proxy()
    try:
        result = await proxy.forward(method, server_path, ...)
        return JSONResponse(content=result, status_code=200)
    except CircuitOpenError:
        if local_fallback:
            return await local_fallback(request)
        raise HTTPException(status_code=503, detail="鏈嶅姟鍣ㄤ笉鍙揪")
    except Exception as e:
        if local_fallback:
            return await local_fallback(request)
        raise

async def _proxy_forward_stream(server_path, request, timeout=300.0, local_fallback=None):
    """SSE 娴佸紡閫忎紶锛岃繙绋嬪け璐ユ椂鍒囨崲鍒版湰鍦?fallback 娴?""
    proxy = await get_server_proxy()
    try:
        async for chunk in proxy.forward_stream("POST", server_path, ...):
            yield chunk
    except Exception:
        if local_fallback:
            async for chunk in await local_fallback(request):
                yield chunk
        else:
            yield _sse({"error": "鏈嶅姟鍣ㄤ笉鍙揪"})
```

### 6.11 璺敱娓呭崟

#### 鍋ュ悍妫€鏌ヨ矾鐢?
| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/` | GET | 鏍瑰仴搴锋鏌?|
| `/health` | GET | 鍋ュ悍鐘舵€?|
| `/health/mcp` | GET | MCP 宸ュ叿鐘舵€?+ 璋冪敤缁熻 |

#### 瀹夊叏妗嗘灦璺敱

| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/safety/status` | GET | 闄嶇骇鐘舵€?+ 鏂矾鍣?+ 閿欒鏃ュ織 |
| `/safety/logs` | GET | 鏈€杩戞棩蹇?|
| `/safety/reset` | POST | 閲嶇疆闄嶇骇鍜屾柇璺櫒 |

#### 璁剧疆璺敱

| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/settings` | GET/POST | 杩愯鏃堕厤缃?+ 鐑洿鏂?|
| `/settings/backend_status` | GET | 鍚庣鐘舵€侊紙鏈嶅姟鍣?MCP/WS锛?|

#### 闊抽璺敱

| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/audio/record` | POST | 鏈湴褰曢煶 |
| `/audio/play` | POST | 鏈湴闊抽鎾斁 |
| `/audio/stop` | POST | 鍋滄鎾斁 |

#### 鍞ら啋璇嶈矾鐢?
| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/wake_word/start` | POST | 鍚姩鍞ら啋妫€娴?|
| `/wake_word/stop` | POST | 鍋滄鍞ら啋妫€娴?|
| `/wake_word/pause` | POST | 鏆傚仠鍞ら啋妫€娴?|
| `/wake_word/resume` | POST | 鎭㈠鍞ら啋妫€娴?|
| `/wake_word/status` | GET | 鍞ら啋妫€娴嬬姸鎬?|

#### 瀵硅瘽浠ｇ悊璺敱

| 绔偣 | 鏂规硶 | 瓒呮椂 | 璇存槑 |
|------|------|------|------|
| `/chat` | POST | 30s | 闈炴祦寮忓璇濅唬鐞?|
| `/chat/stream` | POST | 300s | SSE 娴佸紡瀵硅瘽浠ｇ悊 |
| `/chat/action` | POST | 600s | 甯﹀伐鍏疯皟鐢ㄧ殑瀵硅瘽浠ｇ悊 |
| `/chat/clear` | POST | 30s | 娓呯┖瀵硅瘽鍘嗗彶 |
| `/chat/history` | GET | 30s | 鑾峰彇瀵硅瘽鍘嗗彶 |
| `/chat/context` | GET | 30s | 鑾峰彇涓婁笅鏂囦俊鎭?|

#### 璁板繂浠ｇ悊璺敱

| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/memory/stats` | GET | 璁板繂缁熻 |
| `/memory/list` | GET | 璁板繂鍒楄〃 |
| `/memory/add` | POST | 娣诲姞璁板繂 |
| `/memory/search` | POST | 鎼滅储璁板繂 |
| `/memory/clear` | DELETE | 娓呯┖璁板繂 |
| `/memory/clear-all` | DELETE | 娓呯┖鎵€鏈夎蹇?|

#### STT/TTS 璺敱

| 绔偣 | 鏂规硶 | 瓒呮椂 | 璇存槑 |
|------|------|------|------|
| `/stt/transcribe` | POST | 120s | 璇煶璇嗗埆 |
| `/tts/synthesize` | POST | 120s | 璇煶鍚堟垚 |
| `/voice/chat` | POST | 300s | 璇煶瀵硅瘽 |

#### 缁熻璺敱锛堟湰鍦版墽琛岋級

| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/stats/code` | GET | 浠ｇ爜缁熻锛堢紦瀛橈級 |
| `/stats/code/refresh` | POST | 鍒锋柊缁熻 |
| `/stats/code/full` | GET | 瀹屾暣缁熻锛堝惈绗笁鏂癸級 |
| `/stats/code/full/refresh` | POST | 鍒锋柊瀹屾暣缁熻 |

#### 鐩戞帶璺敱

| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/monitor/system` | GET | 绯荤粺鐩戞帶鏁版嵁 |
| `/monitor/server_health` | GET | 鏈嶅姟鍣ㄥ仴搴风姸鎬?|
| `/monitor/history` | GET | 鍘嗗彶鐩戞帶鏁版嵁 |
| `/monitor/tasks` | GET | 浠诲姟杩借釜 |

#### OpenClaw 璺敱

| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/openclaw/event` | POST | OpenClaw 浜嬩欢 |
| `/openclaw/status` | GET | OpenClaw 鐘舵€?|
| `/openclaw/chat` | POST | OpenClaw 鑱婂ぉ |
| `/openclaw/chat/stream` | POST | OpenClaw 娴佸紡鑱婂ぉ |

#### Claude Code 璺敱

| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/claude/sessions` | POST | 鍒涘缓浼氳瘽 |
| `/claude/sessions/{id}/messages` | POST | 鍙戦€佹秷鎭?|
| `/claude/sessions` | GET | 鍒楀嚭浼氳瘽 |
| `/claude/sessions/{id}` | GET | 鑾峰彇浼氳瘽鍐呭 |
| `/claude/sessions/{id}/stream` | POST | 娴佸紡浼氳瘽 |

#### 鍙鍖栬矾鐢?
| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/visualization/graph` | GET | 鑺傜偣鍥捐氨 |
| `/visualization/events` | GET | SSE 浜嬩欢娴?|
| `/visualization/node/{id}` | GET | 鑺傜偣璇︽儏 |
| `/visualization/clear` | POST | 娓呯┖鍥捐氨 |

#### 鎻愮ず璇嶈矾鐢?
| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/prompts/skills` | GET | 鎶€鑳藉垪琛?|
| `/prompts/skills/sync` | POST | 鍚屾鎶€鑳?|
| `/prompts/reload` | POST | 閲嶈浇鎻愮ず璇?|

#### LangGraph 璺敱

| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/langgraph/health` | GET | 鍋ュ悍妫€鏌?|
| `/langgraph/tools` | GET | 宸ュ叿鍒楄〃 |
| `/langgraph/complex-task` | POST | 澶嶆潅浠诲姟 |
| `/langgraph/approve/{id}` | POST | 鎵瑰噯浠诲姟 |
| `/langgraph/status/{id}` | GET | 浠诲姟鐘舵€?|

#### 浠诲姟缂栨帓璺敱

| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/tasks` | GET | 浠诲姟鍒楄〃 |
| `/tasks/events` | GET | SSE 浠诲姟浜嬩欢 |
| `/tasks/{id}/cancel` | POST | 鍙栨秷浠诲姟 |

#### v1 鍏煎璺敱

| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/v1/{path:path}` | ANY | Anthropic/OpenAI 鍏煎浠ｇ悊 |

#### WebSocket 璺敱

| 绔偣 | 璇存槑 |
|------|------|
| `/ws/ue` | UE5/Three.js 3D 娓叉煋杩炴帴 |
| `/ws/wake` | 鍞ら啋璇嶇姸鎬佹帹閫?|
| `/ws/mcp_client` | MCP 瀹㈡埛绔姸鎬?|

#### 閮ㄧ讲璺敱

| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/deploy/status` | GET | 閮ㄧ讲鐘舵€?|
| `/deploy/progress/{id}` | GET | 閮ㄧ讲杩涘害 |
| `/deploy/list` | GET | 閮ㄧ讲鍒楄〃 |
| `/deploy/start` | POST | 鍚姩閮ㄧ讲 |

### 6.12 鍏ㄥ眬寮傚父澶勭悊

```python
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """鍏ㄥ眬鏈崟鑾峰紓甯稿鐞嗗櫒锛岄槻姝?500 閿欒鐩存帴鏆撮湶缁欑敤鎴枫€?""
    if isinstance(exc, HTTPException):
        raise exc
    logger.error(
        f"鏈崟鑾峰紓甯?[{request.method} {request.url.path}]: "
        f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}"
    )
    return JSONResponse(
        status_code=500,
        content={"detail": f"鍐呴儴閿欒: {type(exc).__name__}: {str(exc)[:200]}"}
    )
```

### 6.13 鍏抽棴浜嬩欢

```python
@app.on_event("shutdown")
async def shutdown_event():
    """鍏抽棴浜嬩欢锛氭竻鐞嗚祫婧?""
    logger.info("[SHUTDOWN] 瀹㈡埛绔悗绔叧闂腑...")
    try:
        await stop_mcp_ws_client()
    except Exception as e:
        logger.warning(f"[SHUTDOWN] 鍋滄 MCP WS 瀹㈡埛绔け璐? {e}")
    try:
        await close_server_proxy()
    except Exception as e:
        logger.warning(f"[SHUTDOWN] 鍏抽棴 ServerProxy 澶辫触: {e}")
    logger.info("[SHUTDOWN] 瀹㈡埛绔悗绔凡鍏抽棴")
```

---

## 7. 瀹㈡埛绔厤缃郴缁?
### 7.1 姒傝堪

**鏂囦欢**锛歚legacy/backend/config.py`锛?47 琛岋級
**妗嗘灦**锛歱ydantic.BaseModel

閰嶇疆绯荤粺绠＄悊瀹㈡埛绔墍鏈夐厤缃弬鏁帮紝鏀寔杩愯鏃剁儹鏇存柊鍜岀幆澧冨彉閲忚鐩栥€?
### 7.2 閰嶇疆绫绘竻鍗?
#### RemoteModelConfig锛堣繙绋嬫ā鍨嬮厤缃級

```python
class RemoteModelConfig(BaseModel):
    """杩滅▼妯″瀷锛圠M Studio 缁熶竴鍚庣锛?""
    enabled: bool = True
    host: str = "xx.xx.xx.xx"
    port: int = 9000
    model: str = "qwen3.6"
    api_key: str = "password"
    timeout: float = 300.0           # 涓绘ā鍨嬭姹傝秴鏃?    retry_interval: float = 30.0     # 閲嶈瘯闂撮殧
    context_window: int = 32768      # 涓婁笅鏂囩獥鍙?```

#### LMStudioConfig锛堟湰鍦?LM Studio 閰嶇疆锛?
```python
class LMStudioConfig(BaseModel):
    """LM Studio LLM 閰嶇疆锛圤penAI 鍏煎 API锛屾湰鍦板鐢級"""
    base_url: str = "http://127.0.0.1:12345/v1"
    api_key: str = "lm-studio"
    model: str = "Qwen3 VL 4B"       # 鏈湴澶囩敤妯″瀷
    temperature: float = 0.7
    max_tokens: int = 2048
    context_window: int = 128000     # 妯″瀷鏈€澶т笂涓嬫枃绐楀彛
    timeout: float = 300.0           # 涓绘ā鍨嬭姹傝秴鏃?    enable_thinking: bool = True     # qwen3.x 鎬濊€冩ā寮?    kv_cache_quantization: str = "Q8_0"  # KV 缂撳瓨閲忓寲
```

#### UITarsConfig锛圲I-TARS 閰嶇疆锛?
```python
class UITarsConfig(BaseModel):
    """UI-TARS 娣峰悎鏋舵瀯閰嶇疆"""
    enabled: bool = True
    server_url: str = ""             # 鏈嶅姟鍣ㄦ贩鍚堟灦鏋勭鐐?    api_key: str = ""
    model: str = "ui-tars"
    timeout: float = 300.0           # 鎺ㄧ悊瓒呮椂
    coordinate_factor: int = 1000    # 鍧愭爣鍥犲瓙
```

#### WhisperConfig锛圫TT 閰嶇疆锛?
```python
class WhisperConfig(BaseModel):
    """faster-whisper STT 閰嶇疆"""
    model_size: str = "base"
    device: str = "cpu"
    compute_type: str = "int8"
    language: str = "zh"
    local_model_dir: str = "whisper_model"
```

#### ChatTTSConfig锛圱TS 閰嶇疆锛?
```python
class ChatTTSConfig(BaseModel):
    """ChatTTS 閰嶇疆"""
    device: str = "cpu"
    speaker_seed: int = 42           # 鍥哄畾闊宠壊
    speed: float = 1.0
    temperature: float = 0.3
```

#### MemoryConfig锛堣蹇嗛厤缃級

```python
class MemoryConfig(BaseModel):
    """鏈湴璁板繂绯荤粺閰嶇疆"""
    enabled: bool = True
    embedding_model: str = "BAAI/bge-m3"
    local_model_dir: str = "embedding_model"
    db_dir: str = "memory_db"
    retrieval_top_k: int = 5
    max_context_tokens: int = 1500
    dedup_threshold: float = 0.85
    extract_interval: int = 1
    type_weights: dict = {
        "semantic": 1.2,
        "episodic": 1.0,
        "summary": 0.8
    }
```

#### WakeWordConfig锛堝敜閱掕瘝閰嶇疆锛?
```python
class WakeWordConfig(BaseModel):
    """璇煶鍞ら啋閰嶇疆"""
    wake_word: str = "Crowl"
    wake_word_variants: list = [

    ]
    vad_aggressiveness: int = 3      # VAD 婵€杩涘害锛?-3锛?    vad_frame_ms: int = 30           # VAD 甯уぇ灏忥紙姣锛?    min_speech_ms: int = 300         # 鏈€灏忚闊虫闀垮害
    max_speech_ms: int = 8000        # 鏈€澶ц闊虫闀垮害
    silence_ms_to_end: int = 700     # 闈欓煶缁撴潫鏃堕暱
    command_max_ms: int = 10000      # 鍛戒护褰曢煶鏈€澶ф椂闀?    command_silence_ms: int = 1000   # 鍛戒护褰曢煶闈欓煶缁撴潫
    echo_suppress_ms: int = 500      # 鍥炲０鎶戝埗鏃堕暱
    wake_whisper_language: str = "zh"
    wake_whisper_beam_size: int = 5
```

#### ServerConfig锛堟湇鍔″櫒浠ｇ悊閰嶇疆锛?
```python
class ServerConfig(BaseModel):
    """鏈嶅姟鍣ㄤ唬鐞嗛厤缃?""
    mode: str = "auto"               # auto / remote / local
    url: str = "http://xx.xx.xx.xx:9000"
    api_key: str = "password"
    device_id: str = "default-device"
    timeout: float = 30.0
    ws_reconnect_intervals: list = [3, 6, 12, 30, 60]
    use_ue5: bool = False
    ue5_exe_path: str = ""           # UE5 鍙墽琛岃矾寰?```

#### BrowserUseConfig锛堟祻瑙堝櫒鑷姩鍖栭厤缃級

```python
class BrowserUseConfig(BaseModel):
    """Browser-Use 娴忚鍣ㄨ嚜鍔ㄥ寲閰嶇疆"""
    enabled: bool = True
    python_exe: str = ""             # 鑷姩鎺㈡祴 3.12鈫?.11鈫扐naconda
    max_steps: int = 50
    timeout_seconds: int = 300
    disable_telemetry: bool = True
    headless: bool = False
```

#### OpenClawConfig锛圤penClaw 閰嶇疆锛?
```python
class OpenClawConfig(BaseModel):
    """OpenClaw Gateway 妗ユ帴閰嶇疆"""
    base_url: str = "http://127.0.0.1:18789"
    timeout: float = 180.0           # CLI 瓒呮椂
    agent_id: str = "main"
```

#### AppConfig锛堝簲鐢ㄦ€婚厤缃級

```python
class AppConfig(BaseModel):
    """搴旂敤鎬婚厤缃?""
    host: str = "127.0.0.1"
    port: int = 8001
    sample_rate: int = 16000
    remote_model: RemoteModelConfig = RemoteModelConfig()
    lm_studio: LMStudioConfig = LMStudioConfig()
    ui_tars: UITarsConfig = UITarsConfig()
    ollama: OllamaConfig = OllamaConfig()
    whisper: WhisperConfig = WhisperConfig()
    chattts: ChatTTSConfig = ChatTTSConfig()
    memory: MemoryConfig = MemoryConfig()
    openclaw: OpenClawConfig = OpenClawConfig()
    browser_use: BrowserUseConfig = BrowserUseConfig()
    wake_word: WakeWordConfig = WakeWordConfig()
    server: ServerConfig = ServerConfig()
    project_root: Path = Path(__file__).parent.parent
    identity_file: Path = Path(__file__).parent.parent / "IDENTITY.md"
    notes_file: Path = Path(__file__).parent.parent / "NOTES.md"
    skill_dir: Path = Path(__file__).parent.parent / "skill"
```

### 7.3 杩愯鏃惰缃寔涔呭寲

```python
_SETTINGS_FILE = Path(__file__).parent.parent / "data" / "runtime_settings.json"

def load_runtime_settings():
    """鍚姩鏃跺姞杞斤紝瑕嗙洊 config.remote_model 鍜?config.server 瀛楁"""
    settings = atomic_read_json(_SETTINGS_FILE, default={})
    # 鏇存柊 config 瀹炰緥

def save_runtime_settings(settings):
    """浣跨敤 safety.atomic_write_json 鍘熷瓙鍐欏叆锛屽苟鐑洿鏂?config 瀹炰緥"""
    with _settings_lock:
        atomic_write_json(_SETTINGS_FILE, settings)
        # 鐑洿鏂?config
```

### 7.4 妯″潡绾у父閲?
```python
SERVER_MODE = os.environ.get("PET_SERVER_MODE", config.server.mode)
SERVER_URL = os.environ.get("PET_SERVER_URL", config.server.url)
SERVER_API_KEY = os.environ.get("PET_API_KEY", config.server.api_key)
DEVICE_ID = os.environ.get("PET_DEVICE_ID", config.server.device_id)
SERVER_TIMEOUT = config.server.timeout
WS_RECONNECT_INTERVALS = config.server.ws_reconnect_intervals
```

### 7.5 璺緞杩佺Щ鍙嬪ソ

鎵€鏈夎矾寰勫熀浜?`Path(__file__).resolve().parent.parent` 璁＄畻锛岄」鐩縼绉诲悗鏃犻渶淇敼锛?
```python
project_root = Path(__file__).resolve().parent.parent
# project_root / "IDENTITY.md"
# project_root / "NOTES.md"
# project_root / "skill"
# project_root / "data" / "runtime_settings.json"
```

UE5 璺緞鑷姩鎺ㄦ柇锛?
```python
if not config.server.ue5_exe_path:
    config.server.ue5_exe_path = str(config.project_root / "ue_project" / "Dist" / "DesktopPet.exe")
```

---

## 8. ServerProxy 杩滅▼浠ｇ悊

### 8.1 姒傝堪

**鏂囦欢**锛歚legacy/backend/proxy.py`锛?20 琛岋級
**渚濊禆**锛歨ttpx銆乻afety锛堟柇璺櫒/闄嶇骇锛夈€乧onfig

ServerProxy 鏄鎴风涓庢湇鍔″櫒涔嬮棿鐨勫敮涓€ HTTP 閫氶亾锛岃礋璐ｆ墍鏈夐潪 WebSocket 璇锋眰鐨勮浆鍙戙€傚畠瀹炵幇浜嗚繛鎺ユ睜澶嶇敤銆佹柇璺櫒淇濇姢銆佸仴搴锋鏌ョ紦瀛樺拰闄嶇骇閫氱煡銆?
### 8.2 ServerProxy 绫?
```python
class ServerProxy:
    """鍗曚緥鏈嶅姟鍣ㄤ唬鐞?""

    def __init__(self, url, api_key, device_id, timeout=30.0):
        self._url = url
        self._api_key = api_key
        self._device_id = device_id
        self._timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None
        self._breaker = get_breaker(
            "server_proxy",
            failure_threshold=5,    # 杩炵画 5 娆″け璐ョ啍鏂?            reset_timeout=60.0,     # 60 绉掑悗鍗婂紑
        )
        self._last_health: Optional[bool] = None
        self._last_health_check: float = 0.0
```

### 8.3 杩炴帴姹犻厤缃?
```python
def _get_client(self) -> httpx.AsyncClient:
    if self._client is None:
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout),
            limits=httpx.Limits(
                max_keepalive_connections=20,
                max_connections=50,
                keepalive_expiry=30.0,
            ),
        )
    return self._client
```

### 8.4 璇锋眰澶存瀯寤?
```python
def _build_headers(self, extra: dict = None) -> dict:
    headers = {
        "X-API-Key": self._api_key,
        "X-Device-Id": self._device_id,
    }
    if extra:
        headers.update(extra)
    return headers
```

### 8.5 HTTP 杞彂

```python
async def forward(self, method, path, json_body=None, raw_content=None,
                  params=None, headers=None, timeout=None):
    """HTTP 杞彂锛堟敮鎸?json_body / raw_content / params锛?""
    # 1. 妫€鏌ユ柇璺櫒鐘舵€?    if self._breaker.state == "open":
        raise CircuitOpenError(
            f"鏈嶅姟鍣ㄦ柇璺櫒宸叉墦寮€",
            component="server_proxy",
            reset_after=self._breaker.reset_timeout
        )

    # 2. 鏋勫缓璇锋眰
    url = f"{self._url}{path}"
    req_headers = self._build_headers(headers)

    # 3. 鍙戦€佽姹?    client = self._get_client()
    response = await client.request(
        method, url,
        json=json_body,
        content=raw_content,
        params=params,
        headers=req_headers,
        timeout=timeout or self._timeout
    )

    # 4. 澶勭悊鍝嶅簲
    if response.status_code < 400:
        self._breaker._on_success()
        degradation_manager.report_recovery("ServerProxy")
        return response.json()
    else:
        self._breaker._on_failure()
        # 闄嶇骇閫氱煡
        if not degradation_manager.is_degraded("ServerProxy"):
            degradation_manager.report_degradation(...)
        raise HTTPException(status_code=response.status_code, ...)
```

### 8.6 SSE 娴佸紡杞彂

```python
async def forward_stream(self, method, path, json_body=None, timeout=300.0):
    """SSE 娴佸紡杞彂锛堝紓姝ョ敓鎴愬櫒锛?""
    url = f"{self._url}{path}"
    req_headers = self._build_headers({"Accept": "text/event-stream"})

    async with self._get_client().stream(
        method, url,
        json=json_body,
        headers=req_headers,
        timeout=timeout
    ) as response:
        if response.status_code != 200:
            # 娴佸紡鍝嶅簲闈?200锛屼粛 yield 閿欒 body 缁欏鎴风
            body = await response.aread()
            yield f"data: {json.dumps({'error': body.decode()[:500]})}\n\n"
            return

        async for line in response.aiter_lines():
            if line:
                yield line + "\n"
```

### 8.7 鍋ュ悍妫€鏌?
```python
async def check_server_health(self, force=False) -> bool:
    """鍋ュ悍妫€鏌ワ紙5 绉掔紦瀛橈級"""
    if not force and (time.time() - self._last_health_check) < 5.0:
        return self._last_health if self._last_health is not None else False

    try:
        client = self._get_client()
        resp = await client.get(f"{self._url}/health", timeout=5.0)
        ok = resp.status_code == 200
    except Exception:
        ok = False

    self._last_health = ok
    self._last_health_check = time.time()
    return ok
```

### 8.8 MCP WebSocket URL

```python
def get_mcp_ws_url(self) -> str:
    """杩斿洖 ws://.../ws/mcp?api_key=...&device_id=..."""
    ws_url = self._url.replace("http://", "ws://").replace("https://", "wss://")
    return f"{ws_url}/ws/mcp?api_key={self._api_key}&device_id={self._device_id}"
```

### 8.9 鍗曚緥绠＄悊

```python
_proxy_lock = asyncio.Lock()
_server_proxy: Optional[ServerProxy] = None

async def get_server_proxy() -> ServerProxy:
    """寮傛鑾峰彇鍗曚緥锛堝甫閿侊級"""
    global _server_proxy
    if _server_proxy is None:
        async with _proxy_lock:
            if _server_proxy is None:
                _server_proxy = ServerProxy(
                    SERVER_URL, SERVER_API_KEY, DEVICE_ID, SERVER_TIMEOUT
                )
    return _server_proxy

def get_server_proxy_sync() -> Optional[ServerProxy]:
    """鍚屾鑾峰彇鍗曚緥锛堜笉瑙﹀彂 httpx 鍒涘缓锛?""
    return _server_proxy
```

### 8.10 鍏抽敭鍙傛暟閫熸煡

| 鍙傛暟 | 鍊?| 璇存槑 |
|------|-----|------|
| 鏂矾鍣ㄥけ璐ラ槇鍊?| 5 娆?| 杩炵画 5 娆″け璐ュ悗鐔旀柇 |
| 鏂矾鍣ㄧ啍鏂椂闀?| 60 绉?| 60 绉掑悗杩涘叆鍗婂紑鐘舵€?|
| 鍋ュ悍妫€鏌ョ紦瀛?| 5 绉?| 閬垮厤棰戠箒妫€鏌?|
| 鍋ュ悍妫€鏌ヨ秴鏃?| 5 绉?| 蹇€熷け璐?|
| 杩炴帴姹?keepalive | 20 | 鏈€澶т繚鎸佽繛鎺ユ暟 |
| 杩炴帴姹犳渶澶ц繛鎺?| 50 | 鏈€澶у苟鍙戣繛鎺ユ暟 |
| keepalive 杩囨湡 | 30 绉?| 绌洪棽杩炴帴杩囨湡鏃堕棿 |
| SSE 榛樿瓒呮椂 | 300 绉?| 娴佸紡鍝嶅簲瓒呮椂 |

---

## 9. UE5 / Three.js 3D 娓叉煋妗ユ帴

### 9.1 姒傝堪

**鏂囦欢**锛歚legacy/backend/ue_bridge.py`锛?06 琛岋級
**渚濊禆**锛歠astapi.WebSocket銆乻afety.get_logger

UEBridge 鏄悗绔笌鍓嶇 3D 娓叉煋绐楀彛涔嬮棿鐨?WebSocket 妗ユ帴鍣紝璐熻矗鎺ㄩ€佽〃鎯呫€佸姩浣溿€佽璇濈姸鎬佸拰鍏夌収鍙樺寲銆?
### 9.2 妯″潡绾у父閲?
```python
VALID_EXPRESSIONS = {
    "idle", "happy", "sad", "angry", "shy",
    "thinking", "sleeping", "excited"
}

VALID_ACTIONS = {
    "wave", "nod", "shake_head", "shrug", "clap", "bow",
    "jump", "tilt_head", "stretch", "angry_stomp", "shy_cover", "think_pose"
}
```

### 9.3 UEState 鐘舵€佺被

```python
class UEState:
    """鍐呭瓨鐘舵€佸崟渚?""
    def __init__(self):
        self.expression: str = "idle"
        self.is_speaking: bool = False
        self.scale: float = 28.0
        self.action: Optional[str] = None
        self.action_timestamp: float = 0.0
        self.ambient_light: float = 2.2
        self.dir_light: float = 1.4
        self.fill_light: float = 0.8

    def to_dict(self) -> dict:
        return {
            "expression": self.expression,
            "is_speaking": self.is_speaking,
            "scale": self.scale,
            "action": self.action,
            "action_timestamp": self.action_timestamp,
            "ambient_light": self.ambient_light,
            "dir_light": self.dir_light,
            "fill_light": self.fill_light,
        }
```

### 9.4 UEBridge 绫?
```python
class UEBridge:
    """3D 娓叉煋妗ユ帴鍣ㄥ崟渚?""

    def __init__(self):
        self._state = UEState()
        self._connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        """鎺ュ彈杩炴帴 + 绔嬪嵆鍙戦€佸畬鏁寸姸鎬?""
        await websocket.accept()
        self._connections.add(websocket)
        # 鏂拌繛鎺ョ珛鍗虫敹鍒板綋鍓嶅畬鏁寸姸鎬?        await websocket.send_json({
            "type": "state_update",
            "state": self._state.to_dict()
        })

    def disconnect(self, websocket: WebSocket):
        """浠庤繛鎺ユ睜绉婚櫎"""
        self._connections.discard(websocket)

    async def handle_message(self, websocket: WebSocket, data: dict):
        """澶勭悊鍓嶇鍙戞潵鐨勬秷鎭?""
        msg_type = data.get("type")
        if msg_type == "ping":
            await websocket.send_json({"type": "pong"})
        elif msg_type == "ready":
            await self.broadcast_state()
        elif msg_type == "set_state":
            self._apply_state_update(data.get("state", {}))
            await self.broadcast_state()
```

### 9.5 鍔ㄤ綔骞挎挱锛堝甫鍘婚噸锛?
```python
async def broadcast_action(self, action_name: str, params: dict = None):
    """骞挎挱涓€娆℃€у姩浣滐紙甯?timestamp 鍘婚噸锛?""
    if action_name not in VALID_ACTIONS:
        logger.warning(f"鏃犳晥鍔ㄤ綔: {action_name}")
        return

    self._state.action = action_name
    self._state.action_timestamp = time.time()

    payload = {
        "type": "action",
        "action": action_name,
        "timestamp": self._state.action_timestamp,
        "params": params or {}
    }
    await self._broadcast_raw(payload)

    # 骞挎挱鍚庣珛鍗虫竻绌?action锛岄伩鍏嶆柊瀹㈡埛绔繛涓婃椂閲嶅瑙﹀彂
    self._state.action = None
```

### 9.6 琛ㄦ儏骞挎挱

```python
async def broadcast_expression(self, expression: str, intensity: float = 1.0):
    """骞挎挱琛ㄦ儏锛堢櫧鍚嶅崟鏍￠獙锛屾湭鐭ラ檷绾т负 idle锛?""
    if expression not in VALID_EXPRESSIONS:
        logger.warning(f"鏈煡琛ㄦ儏 '{expression}'锛岄檷绾т负 idle")
        expression = "idle"

    self._state.expression = expression

    payload = {
        "type": "expression",
        "expression": expression,
        "intensity": intensity
    }
    await self._broadcast_raw(payload)
```

### 9.7 搴曞眰骞挎挱锛堣嚜鍔ㄦ竻鐞嗗け鏁堣繛鎺ワ級

```python
async def _broadcast_raw(self, payload: dict):
    """搴曞眰骞挎挱 + 鑷姩娓呯悊澶辨晥杩炴帴"""
    dead = set()
    for ws in self._connections:
        try:
            await ws.send_json(payload)
        except Exception as e:
            logger.debug(f"骞挎挱澶辫触锛屾爣璁拌繛鎺ヤ负澶辨晥: {e}")
            dead.add(ws)

    # 缁熶竴娓呯悊澶辨晥杩炴帴
    for ws in dead:
        self._connections.discard(ws)
```

### 9.8 WebSocket 鍗忚

**鏈嶅姟绔啋鍓嶇**锛?- `state_update`锛氬畬鏁寸姸鎬佹洿鏂?- `action`锛氫竴娆℃€у姩浣滐紙甯?timestamp 鍘婚噸锛?- `expression`锛氳〃鎯呭垏鎹?- `pong`锛氬績璺冲搷搴?
**鍓嶇鈫掓湇鍔＄**锛?- `ping`锛氬績璺宠姹?- `ready`锛氬墠绔氨缁€氱煡
- `set_state`锛氬墠绔富鍔ㄦ洿鏂扮姸鎬侊紙鍏夌収銆乻cale锛?
### 9.9 鍗曚緥

```python
_ue_bridge: Optional[UEBridge] = None

def get_ue_bridge() -> UEBridge:
    global _ue_bridge
    if _ue_bridge is None:
        _ue_bridge = UEBridge()
    return _ue_bridge
```

---

## 10. MCP WebSocket 瀹㈡埛绔?
### 10.1 姒傝堪

**鏂囦欢**锛歚legacy/backend/mcp_ws_client.py`锛?17 琛岋級
**渚濊禆**锛歸ebsockets銆乻afety銆乧onfig

MCPWebSocketClient 鏄鎴风涓庢湇鍔″櫒涔嬮棿鐨?WebSocket 闀胯繛鎺ュ鎴风锛岀敤浜庢帴鏀舵湇鍔″櫒鍙戞潵鐨?MCP 宸ュ叿璋冪敤璇锋眰骞跺湪鏈湴鎵ц鍚庤繑鍥炵粨鏋溿€?
### 10.2 妯″潡绾у父閲?
```python
MCP_WS_SECRET = os.environ.get(
    "MCP_WS_SECRET",
    "password"
).encode("utf-8")

HEARTBEAT_INTERVAL = 30.0    # 蹇冭烦闂撮殧
TOOL_CALL_TIMEOUT = 60       # 榛樿宸ュ叿璋冪敤瓒呮椂
```

### 10.3 `_get_app()` 鍑芥暟

瑙ｅ喅 Python 妯″潡閲嶅瀵煎叆闂锛?
```python
def _get_app():
    """鑾峰彇 FastAPI app 瀹炰緥锛岄伩鍏嶉噸澶嶅鍏?""
    # 浼樺厛浠?__main__ 鑾峰彇锛坧ython main.py 鍚姩锛?    main_mod = sys.modules.get("__main__")
    if main_mod and hasattr(main_mod, "app"):
        return main_mod.app

    # 鍏舵浠?main 妯″潡鑾峰彇锛坲vicorn main:app 鍚姩锛?    main_mod = sys.modules.get("main")
    if main_mod and hasattr(main_mod, "app"):
        return main_mod.app

    # 鍏滃簳锛歩mport main
    from main import app as _app
    return _app
```

鍏抽敭淇锛氶伩鍏?`from main import app` 鍦?`__main__` 妯″紡涓嬮噸鏂板姞杞?main.py 瀵艰嚧 `app.state.mcp` 涓?None銆?
### 10.4 MCPWebSocketClient 绫?
```python
class MCPWebSocketClient:
    """MCP WS 瀹㈡埛绔崟渚?""

    def __init__(self, tool_executor=None, ws_url=None):
        self._tool_executor = tool_executor or self._default_tool_executor
        self._ws_url = ws_url
        self._websocket = None
        self._reconnect_task = None
        self._heartbeat_task = None
        self._running = False
        self._reconnect_attempts = 0
```

### 10.5 HMAC 绛惧悕楠岃瘉

```python
def _verify_hmac(self, call_id, tool_name, args_json, timestamp, signature):
    """HMAC-SHA256 绛惧悕楠岃瘉"""
    # 鏃堕棿鎴冲宸?卤60 绉掞紙闃查噸鏀炬敾鍑伙級
    now = int(time.time())
    if abs(now - timestamp) > 60:
        return False

    # 鏋勫缓娑堟伅
    message = f"{call_id}|{tool_name}|{args_json}|{timestamp}".encode("utf-8")

    # 璁＄畻鏈熸湜绛惧悕
    expected = hmac.new(MCP_WS_SECRET, message, hashlib.sha256).hexdigest()

    # 甯搁噺鏃堕棿姣旇緝锛堥槻鏃跺簭鏀诲嚮锛?    return hmac.compare_digest(expected, signature)
```

### 10.6 鏂嚎閲嶈繛

```python
async def _run_with_reconnect(self):
    """涓诲惊鐜細杩炴帴鈫掔洃鍚啋閲嶈繛"""
    while self._running:
        try:
            url = self._get_ws_url()
            async with websockets.connect(
                url,
                ping_interval=None,    # 鑷繁瀹炵幇蹇冭烦
                ping_timeout=None,
                close_timeout=5,
                open_timeout=10,
                max_size=50 * 1024 * 1024,  # 50MB锛堟埅鍥惧彲鑳借緝澶э級
            ) as websocket:
                self._websocket = websocket
                self._reconnect_attempts = 0
                degradation_manager.report_recovery("MCPWebSocket")

                # 鍚姩蹇冭烦
                self._heartbeat_task = asyncio.create_task(
                    self._heartbeat_loop(websocket)
                )

                # 娉ㄥ唽宸ュ叿
                await self._register_tools(websocket)

                # 鐩戝惉娑堟伅
                await self._listen(websocket)

        except ConnectionClosed:
            logger.warning("MCP WebSocket 杩炴帴鍏抽棴")
        except InvalidStatusCode as e:
            logger.error(f"MCP WebSocket 鎻℃墜琚嫆缁? status={e.status_code}")
        except Exception as e:
            logger.error(f"MCP WebSocket 閿欒: {type(e).__name__}: {e}")

        # 闄嶇骇閫氱煡
        degradation_manager.report_degradation(
            "MCPWebSocket", DegradationLevel.DEGRADED,
            "MCP WebSocket 杩炴帴鏂紑",
            "宸ュ叿璋冪敤灏嗘棤娉曢€氳繃鏈嶅姟鍣ㄥ洖璋冩墽琛?
        )

        # 鎸囨暟閫€閬块噸杩?        intervals = WS_RECONNECT_INTERVALS or [3, 6, 12, 30, 60]
        delay = intervals[min(self._reconnect_attempts, len(intervals) - 1)]
        self._reconnect_attempts += 1
        await asyncio.sleep(delay)
```

### 10.7 宸ュ叿璋冪敤澶勭悊

```python
async def _handle_mcp_call(self, websocket, msg):
    """楠岃瘉绛惧悕鈫掕皟鐢ㄥ伐鍏封啋鍥炰紶缁撴灉"""
    call_id = msg.get("call_id", "")
    tool_name = msg.get("tool", "")
    args = msg.get("args", {})
    timestamp = msg.get("timestamp", 0)
    signature = msg.get("hmac", "")

    # 1. HMAC 绛惧悕楠岃瘉
    args_json = json.dumps(args, sort_keys=True)
    if not self._verify_hmac(call_id, tool_name, args_json, timestamp, signature):
        await self._send_result(websocket, call_id, {
            "ok": False,
            "error": "HMAC 绛惧悕楠岃瘉澶辫触"
        })
        return

    # 2. 鎵ц宸ュ叿璋冪敤
    call_timeout = msg.get("timeout", TOOL_CALL_TIMEOUT)
    try:
        result = await asyncio.wait_for(
            self._tool_executor(tool_name, args),
            timeout=call_timeout
        )
    except asyncio.TimeoutError:
        result = {"ok": False, "error": f"宸ュ叿璋冪敤瓒呮椂 ({call_timeout}s)", "timeout": True}
    except Exception as e:
        result = {"ok": False, "error": f"{type(e).__name__}: {str(e)[:200]}"}

    # 3. 鍥炰紶缁撴灉
    await self._send_result(websocket, call_id, result)
```

### 10.8 榛樿宸ュ叿鎵ц鍣?
```python
async def _default_tool_executor(self, tool_name: str, args: dict):
    """榛樿鎵ц鍣紙閫氳繃 _get_app() 鑾峰彇 MCP Client锛?""
    app = _get_app()
    if not app or not getattr(app.state, "mcp", None):
        return {"ok": False, "error": "MCP Client 鏈氨缁?}

    mcp = app.state.mcp
    try:
        result = await asyncio.to_thread(mcp.call_tool, tool_name, args)
        return {"ok": True, "result": result}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:200]}"}
```

### 10.9 蹇冭烦淇濇椿

```python
async def _heartbeat_loop(self, websocket):
    """30 绉掑績璺充繚娲?""
    while self._running and self._websocket is websocket:
        try:
            await asyncio.sleep(HEARTBEAT_INTERVAL)
            await websocket.send_json({
                "type": "heartbeat",
                "timestamp": int(time.time())
            })
        except Exception:
            break
```

### 10.10 宸ュ叿娉ㄥ唽

```python
async def _register_tools(self, websocket):
    """鍚戞湇鍔″櫒娉ㄥ唽鍙敤宸ュ叿鍒楄〃"""
    app = _get_app()
    tools = getattr(app.state, "tools", []) if app else []
    if tools:
        await websocket.send_json({
            "type": "register_tools",
            "tools": [{"name": t.name, "description": t.description} for t in tools]
        })
```

### 10.11 鍏抽敭鍙傛暟

| 鍙傛暟 | 鍊?| 璇存槑 |
|------|-----|------|
| 蹇冭烦闂撮殧 | 30 绉?| WebSocket 淇濇椿 |
| 閲嶈繛闂撮殧 | 3/6/12/30/60 绉?| 鎸囨暟閫€閬?|
| 娑堟伅鏈€澶?| 50 MB | 鎴浘鍙兘杈冨ぇ |
| HMAC 鏃堕棿鎴冲宸?| 卤60 绉?| 闃查噸鏀炬敾鍑?|
| 榛樿宸ュ叿瓒呮椂 | 60 绉?| 鏈嶅姟鍣ㄥ彲瑕嗙洊 |

---

## 11. LLM 瀹㈡埛绔郴缁?
### 11.1 姒傝堪

**鏂囦欢**锛歚legacy/backend/llm/ollama_client.py`锛?478 琛岋級

LLM 瀹㈡埛绔郴缁熸槸瀹㈡埛绔殑鏍稿績缁勪欢锛岃礋璐ｏ細

- 缁存姢瀵硅瘽鍘嗗彶
- 鏋勫缓鍙戦€佺粰 LLM 鐨?messages
- 涓婁笅鏂囧垎绾у帇缂?- 娴佸紡瑙ｆ瀽鎬濊€冨唴瀹?- 宸ュ叿璋冪敤寰幆
- 澶氬悗绔嚜鍔?fallback
- 璁板繂涓婁笅鏂囨敞鍏?
### 11.2 杈呭姪鍑芥暟

#### `_now_ts()`

```python
def _now_ts() -> str:
    """杩斿洖褰撳墠鏃堕棿鐨?'YYYY-MM-DD HH:MM:SS' 瀛楃涓?""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
```

#### `_format_msg_for_llm(msg)`

鎶婂甫 timestamp 鐨勫巻鍙叉秷鎭牸寮忓寲涓哄彂缁?LLM 鐨勬秷鎭紙content 鍓嶅姞鏃堕棿鎴筹級銆傚鏋滄秷鎭寘鍚浘鐗囷紝杩斿洖 OpenAI 澶氭ā鎬?content 鏁扮粍鏍煎紡锛?
```python
def _format_msg_for_llm(msg: Dict) -> Dict:
    ts = msg.get("timestamp")
    content = msg.get("content", "")
    images = msg.get("images") or []
    text_prefix = f"[{ts}] {content}" if ts else content

    if images:
        content_parts = [{"type": "text", "text": text_prefix}]
        for img in images:
            mime = img.get("mime", "image/png")
            b64 = img.get("base64", "")
            if b64:
                content_parts.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:{mime};base64,{b64}"}
                })
        return {"role": msg["role"], "content": content_parts}

    return {"role": msg["role"], "content": text_prefix}
```

#### `_estimate_tokens(text)`

```python
def _estimate_tokens(text: str) -> int:
    """绮楃暐浼扮畻 token 鏁帮細瀛楃鏁?/ 4锛堜腑鏂囧亸淇濆畧锛?""
    return max(1, len(text) // 4)
```

#### `_estimate_message_tokens(msg)`

```python
def _estimate_message_tokens(msg: Dict) -> int:
    """浼扮畻鍗曟潯娑堟伅鐨?token 鏁?""
    content = msg.get("content") or ""
    images = msg.get("images") or []
    base = _estimate_tokens(content) + 4  # role 鍜屾牸寮忓紑閿€
    image_tokens = len(images) * 256      # 鍥剧墖鎸夋瘡寮犵害 256 tokens 浼扮畻
    return base + image_tokens
```

### 11.3 涓婁笅鏂囧垎绾у帇缂?
```python
def _compress_messages(messages: List[Dict], context_window: int) -> Tuple[List[Dict], float]:
    """
    涓婁笅鏂囧垎绾у帇缂┿€?
    瑙勫垯锛?      - 绱鍗犳瘮 <= 10%锛氫笉鍘嬬缉
      - 10% < 绱鍗犳瘮 <= 60%锛氬鏃ф秷鎭腑鐨?tool 缁撴灉鍙繚鐣?executed/finished/error 鎽樿
      - 绱鍗犳瘮 > 60%锛氬鏃ф秷鎭繘涓€姝ュ垹闄?<think>...</think> 鎬濊€冭繃绋?
    鍘嬬缉鎸夋秷鎭椂闂撮『搴忚繘琛岋紙瓒婃棫鐨勬秷鎭秺鏃╄鍘嬬缉锛夛紝鏈€杩戠殑娑堟伅淇濇寔瀹屾暣銆?    杩斿洖 (鍘嬬缉鍚庣殑娑堟伅鍒楄〃, 鍘嬬缉鐜?0.0~1.0)銆?    """
    if not messages or context_window <= 0:
        return messages, 0.0

    original_tokens = sum(_estimate_message_tokens(m) for m in messages)
    if original_tokens <= int(context_window * 0.1):
        return messages, 0.0

    compressed = [dict(m) for m in messages]
    cumulative = 0
    level2_applied = 0
    level1_applied = 0

    for msg in compressed:
        cumulative += _estimate_message_tokens(msg)
        ratio = cumulative / context_window

        if ratio > 0.6:
            # Level 2锛氬垹闄?assistant 涓殑鎬濊€冭繃绋?            if msg.get("role") == "assistant":
                content = msg.get("content", "")
                new_content = re.sub(r'<think>.*?</think>', '', content, flags=re.DOTALL).strip()
                if new_content != content:
                    msg["content"] = new_content
                    level2_applied += 1
            # Level 2 涔熷寘鍚?Level 1 鐨?tool 鍘嬬缉
            if msg.get("role") == "tool":
                _compress_tool_message(msg)
                level1_applied += 1
        elif ratio > 0.1:
            # Level 1锛歵ool 缁撴灉鍙繚鐣欐墽琛屾憳瑕?            if msg.get("role") == "tool":
                _compress_tool_message(msg)
                level1_applied += 1

    compressed_tokens = sum(_estimate_message_tokens(m) for m in compressed)
    compression_rate = (original_tokens - compressed_tokens) / original_tokens
    return compressed, max(0.0, min(1.0, compression_rate))
```

#### `_compress_tool_message(msg)`

```python
def _compress_tool_message(msg: Dict):
    """鎶?tool 缁撴灉鍘嬬缉涓哄彧淇濈暀鎵ц鐘舵€佹憳瑕?""
    content = msg.get("content", "")
    try:
        data = json.loads(content)
    except Exception:
        return
    if not isinstance(data, dict):
        return
    simplified = {
        "executed": data.get("executed", False),
        "finished": data.get("finished", False),
    }
    if data.get("error"):
        simplified["error"] = str(data["error"])[:120]
    msg["content"] = json.dumps(simplified, ensure_ascii=False)
```

### 11.4 StreamThinkParser 鐘舵€佹満

娴佸紡瑙ｆ瀽鎬濊€冨唴瀹逛笌鍥炲鏂囨湰锛屾敮鎸佷袱绉嶆€濊€冩潵婧愶細

- `delta.reasoning_content`锛圠M Studio / Qwen3 绯诲垪锛?- `delta.content` 涓殑 `<think>...</think>` 鏍囩

```python
class StreamThinkParser:
    """娴佸紡瑙ｆ瀽鎬濊€冨唴瀹逛笌鍥炲鏂囨湰"""

    def __init__(self):
        self.state = "initial"   # initial / thinking / replying
        self.pending = ""        # 璺?chunk 鐨勪笉瀹屾暣鏍囩缂撳啿
        self.thinking = ""       # 绱Н鐨勫畬鏁存€濊€冩枃鏈?        self.reply = ""          # 绱Н鐨勫畬鏁村洖澶嶆枃鏈?
    def feed(self, text: str, reasoning: Optional[str] = None) -> Tuple[str, str]:
        """鍠傚叆涓€娈垫枃鏈拰鍙€夌殑 reasoning_content锛岃繑鍥?(thinking_part, reply_part)"""
        out_thinking = ""
        out_reply = ""

        # 浼樺厛澶勭悊 reasoning_content锛堢嫭绔嬪瓧娈碉紝涓嶉渶瑕佹爣绛捐В鏋愶級
        if reasoning:
            out_thinking += reasoning
            self.thinking += reasoning

        if not text:
            return out_thinking, out_reply

        buf = self.pending + text
        self.pending = ""

        while buf:
            if self.state == "initial":
                if buf.startswith("<think>"):
                    buf = buf[7:]
                    self.state = "thinking"
                elif len(buf) < 7 and "<think>".startswith(buf):
                    # 鍙兘鏄?<think> 鏍囩鐨勫墠缂€
                    self.pending = buf
                    break
                else:
                    self.state = "replying"
                    continue

            elif self.state == "thinking":
                idx = buf.find("</think>")
                if idx >= 0:
                    out_thinking += buf[:idx]
                    self.thinking += buf[:idx]
                    buf = buf[idx + 8:]
                    self.state = "replying"
                else:
                    # 妫€鏌ユ湯灏炬槸鍚︽湁 </think> 鐨勯儴鍒嗗墠缂€
                    partial = ""
                    for i in range(min(8, len(buf)), 0, -1):
                        if buf.endswith("</think>"[:i]):
                            partial = buf[-i:]
                            break
                    if partial:
                        out_thinking += buf[:-len(partial)]
                        self.thinking += buf[:-len(partial)]
                        self.pending = partial
                    else:
                        out_thinking += buf
                        self.thinking += buf
                    break

            elif self.state == "replying":
                out_reply += buf
                self.reply += buf
                break

        return out_thinking, out_reply

    def flush(self) -> Tuple[str, str]:
        """娴佺粨鏉熷悗璋冪敤锛岃繑鍥炵紦鍐插尯涓墿浣欑殑鍐呭"""
        if not self.pending:
            return "", ""
        if self.state == "thinking":
            self.thinking += self.pending
            return self.pending, ""
        else:
            self.reply += self.pending
            return "", self.pending
```

### 11.5 BaseLLMClient 鍩虹被

```python
class BaseLLMClient:
    """LLM 瀹㈡埛绔熀绫伙細缁熶竴缁存姢瀵硅瘽鍘嗗彶"""

    # 鍙戦€佺粰妯″瀷鏃舵渶澶氫繚鐣欑殑鏈€杩戝璇濊疆鏁?    MAX_HISTORY_TURNS = 10

    def __init__(self):
        self.conversation_history: List[Dict[str, str]] = history_storage.load_history()

    def _build_messages(self, user_message: str, images: list = None) -> List[Dict[str, Any]]:
        """鏋勫缓鍙戠粰 LLM 鐨?messages锛堝惈 system + 璁板繂 + 鍘嗗彶 + 褰撳墠鐢ㄦ埛娑堟伅锛?""
        # 褰撳墠鐢ㄦ埛娑堟伅甯﹀綋鍓嶆椂闂存埑
        self.conversation_history.append({
            "role": "user",
            "content": user_message,
            "timestamp": _now_ts(),
            "images": images or []
        })

        messages = [{"role": "system", "content": get_system_prompt()}]

        # 娉ㄥ叆璁板繂涓婁笅鏂囷紙濡傛灉鍚敤锛?        if config.memory.enabled:
            try:
                from memory.memory_manager import memory_manager
                memory_context = memory_manager.get_memory_context(user_message)
                if memory_context:
                    messages.append({"role": "system", "content": memory_context})
            except Exception as e:
                print(f"[LLM] 璁板繂妫€绱㈠け璐? {type(e).__name__}: {e}")

        # 鍙戦€佺粰妯″瀷鏃舵埅鏂嚦鏈€杩?N 杞?        max_history_messages = self.MAX_HISTORY_TURNS * 2
        history_to_send = self.conversation_history
        if len(self.conversation_history) > max_history_messages:
            history_to_send = self.conversation_history[-max_history_messages:]

        # 鍘嗗彶 + 褰撳墠娑堟伅閮藉姞鏃堕棿鎴冲墠缂€鍙戠粰 LLM
        messages += [_format_msg_for_llm(m) for m in history_to_send]

        # 濡傛灉鏈夊浘鐗囷紝灏嗘渶鍚庝竴鏉＄敤鎴锋秷鎭敼涓哄妯℃€?content 鏍煎紡
        if images and len(images) > 0:
            last_msg = messages[-1] if messages else None
            if last_msg and last_msg.get("role") == "user":
                text_content = last_msg["content"]
                content_parts = [{"type": "text", "text": text_content}]
                for img in images:
                    mime = img.get("mime", "image/png")
                    b64 = img.get("base64", "")
                    if b64:
                        content_parts.append({
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime};base64,{b64}"}
                        })
                last_msg["content"] = content_parts

        return messages

    def _save_turn(self, assistant_message: str):
        self.conversation_history.append({
            "role": "assistant",
            "content": assistant_message,
            "timestamp": _now_ts()
        })
        history_storage.save_history(self.conversation_history)

    def _rollback_user(self):
        if self.conversation_history and self.conversation_history[-1].get("role") == "user":
            self.conversation_history.pop()

    def clear_history(self):
        self.conversation_history.clear()
        history_storage.clear_history()
```

### 11.6 LMStudioClient 涓诲姏瀹炵幇

LMStudioClient 缁ф壙 BaseLLMClient锛屽疄鐜帮細

- 鍙屽悗绔嚜鍔?fallback锛堣繙绋嬩紭鍏堬紝鏈湴鍏滃簳锛?- 娴佸紡瀵硅瘽锛坄chat_stream`锛?- 甯﹀伐鍏疯皟鐢ㄧ殑瀵硅瘽锛坄chat_with_tools_iter`锛?- 鐪熷疄 context_window 鍔ㄦ€佽幏鍙?- 宸ュ叿璋冪敤寰幆锛堟渶澶?8 杞級
- 宸ュ叿缁撴灉鍒嗙骇澶勭悊

#### 鍙屽悗绔嚜鍔?fallback

```python
def _get_active_client_and_model(self):
    """浼樺厛杩滅▼ LM Studio 缁熶竴鍚庣锛屽け璐ユ椂鍥為€€鏈湴"""
    # 妫€鏌ユ槸鍚﹀湪寮哄埗鏈湴妯″紡
    if hasattr(self, '_force_local_until') and time.time() < self._force_local_until:
        return self._local_client, config.lm_studio.model

    # 灏濊瘯杩滅▼
    if config.remote_model.enabled:
        try:
            # 鍋ュ悍妫€鏌ワ紙5 绉掕秴鏃讹級
            if self._check_remote_health():
                return self._remote_client, config.remote_model.model
        except Exception:
            pass

    # 鍥為€€鏈湴
    return self._local_client, config.lm_studio.model
```

#### 宸ュ叿璋冪敤寰幆

```python
def chat_with_tools_iter(self, user_message, images=None, max_steps=8):
    """甯﹀伐鍏疯皟鐢ㄧ殑瀵硅瘽鐢熸垚鍣?""
    messages = self._build_messages(user_message, images)
    tools = self._get_tool_schemas()
    display_record = []  # 鍓嶇灞曠ず鎭㈠

    for step in range(max_steps):
        # 1. 璋冪敤 LLM锛堟祦寮忥級
        for event in self._call_llm_stream(messages, tools):
            if event["type"] == "thinking_chunk":
                yield {"type": "thinking_chunk", "content": event["content"]}
            elif event["type"] == "reply_chunk":
                yield {"type": "reply_chunk", "content": event["content"]}

        # 2. 妫€鏌ユ槸鍚︽湁宸ュ叿璋冪敤
        if not tool_calls:
            # 鏃犲伐鍏疯皟鐢?鈫?鏈€缁堝洖澶?            self._save_turn(full_reply)
            yield {"type": "done", "reply": full_reply}
            return

        # 3. 鎵ц宸ュ叿
        for tc in tool_calls:
            tool_name = tc["function"]["name"]
            tool_args = json.loads(tc["function"]["arguments"])

            yield {"type": "tool_calling", "name": tool_name, "args": tool_args}

            # 鎵ц宸ュ叿
            result = self._execute_tool(tool_name, tool_args)

            # 宸ュ叿缁撴灉鍒嗙骇澶勭悊
            if tool_name == "screenshot":
                # screenshot 涓嶅洖浼?base64 缁欐枃鏈ā鍨?                result_summary = {"size": result.get("size"), "captured": True}
            elif tool_name == "execute_action":
                # 绮剧畝涓烘憳瑕?                result_summary = {"executed": result.get("executed"), "steps": result.get("steps")}
            elif tool_name == "execute_command":
                # 鎴柇鍒?2000 瀛楃
                result_summary = str(result)[:2000]
            else:
                result_summary = result

            # 鍔犲叆涓婁笅鏂?            messages.append({"role": "tool", "content": json.dumps(result_summary, ensure_ascii=False)})

            yield {"type": "tool_result", "name": tool_name, "result": result}

    # 杈惧埌鏈€澶ц疆娆?    yield {"type": "done", "reply": full_reply, "max_steps_reached": True}
```

### 11.7 load_skill 宸ュ叿

`load_skill` 鏄湰鍦板鐞嗙殑宸ュ叿锛屼笉缁忚繃 MCP锛?
```python
def _execute_load_skill(self, args):
    """鍔犺浇鎶€鑳芥枃浠跺唴瀹瑰埌褰撳墠瀵硅瘽涓婁笅鏂?""
    skill_name = args.get("name", "")
    content = load_skill(skill_name)
    if content:
        return {
            "status": "loaded",
            "skill": skill_name,
            "content": content,
            "instruction": "浠ヤ笅鎶€鑳藉凡鍔犺浇锛岃鍩轰簬鎶€鑳藉唴瀹逛娇鐢ㄧ浉搴斿伐鍏枫€傛妧鑳藉唴瀹逛粎鐢ㄤ簬褰撳墠瀵硅瘽杞€?
        }
    return {"status": "error", "error": f"鎶€鑳?'{skill_name}' 涓嶅瓨鍦?}
```

### 11.8 妯″潡绾у崟渚?
```python
llm_client = LMStudioClient()
```

---

## 12. MCP 宸ュ叿绯荤粺

### 12.1 姒傝堪

MCP 宸ュ叿绯荤粺鏄鎴风鐨勬牳蹇冭兘鍔涳紝閫氳繃 JSON-RPC over stdio 涓庡瓙杩涚▼閫氫俊锛屾彁渚?34 涓伐鍏疯鐩栨闈㈡搷浣溿€佹枃浠剁鐞嗐€丆laude Code銆佹祻瑙堝櫒鑷姩鍖栥€侀煶涔愭挱鏀俱€佹枃妗ｈВ鏋愮瓑銆?
### 12.2 MCP 瀹㈡埛绔紙desktop_action_client.py锛?
**鏂囦欢**锛歚legacy/backend/mcp/desktop_action_client.py`锛?95 琛岋級

#### MCPInitStatus 鐘舵€佽窡韪?
```python
@dataclass
class MCPInitStatus:
    stage: str = "idle"           # idle / starting / ready / error
    progress: float = 0.0         # 0.0 ~ 1.0
    message: str = ""
    error: Optional[str] = None
```

#### DesktopActionClient 绫?
```python
class DesktopActionClient:
    """MCP 瀹㈡埛绔富绫?""

    def __init__(self):
        self._server_process = None
        self._server_stale = False  # 鐘舵€佹崯鍧忔爣璁?        self._stderr_thread = None
        self._stderr_lines = deque(maxlen=100)  # stderr 缂撳瓨

    def start(self):
        """鍚姩 MCP Server 瀛愯繘绋?""
        python_exe = _resolve_server_python()
        self._server_process = subprocess.Popen(
            [python_exe, __file__],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=0,  # 鏃犵紦鍐蹭簩杩涘埗 pipe
            creationflags=CREATE_NO_WINDOW,  # Windows 闅愯棌绐楀彛
        )
        # 鍚姩 stderr 娑堣垂绾跨▼
        self._stderr_thread = threading.Thread(target=self._consume_stderr, daemon=True)
        self._stderr_thread.start()

    def _ensure_alive(self):
        """杩涚▼涓嶅瓨娲绘垨鐘舵€佹崯鍧忔椂鑷姩閲嶅惎"""
        if self._server_stale or not self.is_alive():
            if self._server_stale:
                logger.warning("Server 鐘舵€佸凡鎹熷潖锛屾鍦ㄩ噸鍚?..")
                self._server_stale = False
            self.stop()
            self.start()

    def call_tool(self, name: str, args: dict, timeout: float = None):
        """璋冪敤宸ュ叿"""
        self._ensure_alive()

        # 宸ュ叿璋冪敤瓒呮椂鍒嗙骇
        if name == "execute_action":
            timeout = 600.0  # UI-TARS 鎺ㄧ悊
        elif name.startswith("claude_"):
            timeout = None   # 鏃犺秴鏃讹紙澶у瀷椤圭洰鍙兘寰堜箙锛?        elif name == "office_cli":
            timeout = 200.0
        else:
            timeout = 120.0

        # 鍙戦€?JSON-RPC 璇锋眰
        request = {
            "jsonrpc": "2.0",
            "method": "tools/call",
            "params": {"name": name, "arguments": args},
            "id": self._next_id()
        }
        self._server_process.stdin.write(json.dumps(request).encode() + b"\n")
        self._server_process.stdin.flush()

        # 甯﹁秴鏃剁殑 stdout 璇诲彇
        result = self._read_response(timeout)
        return result
```

#### Windows 瀛愯繘绋嬩紭鍖?
- `CREATE_NO_WINDOW` 闅愯棌鎺у埗鍙扮獥鍙?- `bufsize=0` 鏃犵紦鍐蹭簩杩涘埗 pipe锛岄伩鍏?Anaconda/Windows 闈?UTF-8 鐜瑙ｇ爜宕╂簝
- stderr 鍚庡彴娑堣垂绾跨▼锛岀紦瀛樻渶杩?100 琛岀敤浜庤瘖鏂?
#### 宸ュ叿璋冪敤瓒呮椂鍒嗙骇

| 宸ュ叿绫诲瀷 | 瓒呮椂 | 璇存槑 |
|---------|------|------|
| `execute_action` | 600s | UI-TARS 鎺ㄧ悊鍙兘寰堟參 |
| `claude_*` | 鏃犺秴鏃?| 澶у瀷椤圭洰鍙兘寰堜箙 |
| `office_cli` | 200s | Office 鎿嶄綔 |
| 鍏朵粬 | 120s | 榛樿瓒呮椂 |

### 12.3 MCP 鏈嶅姟鍣紙desktop_action_server.py锛?
**鏂囦欢**锛歚legacy/backend/mcp/desktop_action_server.py`锛?022 琛岋級

MCP 鏈嶅姟鍣ㄤ綔涓哄瓙杩涚▼杩愯锛岄€氳繃 stdin/stdout JSON-RPC 涓庡鎴风閫氫俊銆?
#### 鏍稿績宸ュ叿

| 宸ュ叿鍚?| 鍙傛暟 | 浣滅敤 |
|--------|------|------|
| `screenshot` | 锛堟棤锛?| 鎴彇鍏ㄥ睆锛屾寜闇€缂╂斁鍒?1600px 瀹藉唴锛岃繑鍥?base64 PNG + 灏哄 |
| `execute_action` | `instruction` (string), `timeout` (int, 30-900, default 300) | UI-TARS 鑷劧璇█鎸囦护鎵ц |
| `execute_command` | `command` (string), `shell` (cmd/powershell), `timeout` (int), `use_shell` (bool) | 缁堢鍛戒护鎵ц |

#### 鎴浘宸ュ叿

```python
def tool_screenshot(args):
    """鎴睆宸ュ叿"""
    _ensure_imported()  # 寤惰繜瀵煎叆 mss/PIL

    # 鎴彇鍏ㄥ睆
    with mss.mss() as sct:
        monitor = sct.monitors[1]
        screenshot = sct.grab(monitor)
        img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")

    orig_w, orig_h = img.size
    scale = 1.0

    # 瓒呰繃 1600px 瀹藉害鎸夋瘮渚嬬缉灏?    if orig_w > SCREENSHOT_MAX_WIDTH:
        scale = SCREENSHOT_MAX_WIDTH / orig_w
        new_w = int(orig_w * scale)
        new_h = int(orig_h * scale)
        img = img.resize((new_w, new_h), Image.LANCZOS)

    _last_screenshot_scale = scale  # 淇濆瓨渚涘潗鏍囪繕鍘?
    # 杞?base64
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    b64 = base64.b64encode(buffer.getvalue()).decode()

    return {
        "image": b64,
        "width": img.size[0],
        "height": img.size[1],
        "original_width": orig_w,
        "original_height": orig_h,
        "scale": scale
    }
```

#### DPI 鎰熺煡

```python
if sys.platform == "win32":
    ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PER_MONITOR_AWARE_V2
```

#### 鍗遍櫓鍛戒护榛戝悕鍗?
```python
_DANGEROUS_PATTERNS = [
    "format ", "formatting", "shutdown", "restart", "rmdir /s",
    "rd /s", "del /f /s /q", "rm -rf", "reg delete",
    "diskpart", "cipher /w", "takeown /f",
]
```

#### 宸ュ叿闆嗗姩鎬佸悎骞?
```python
# 鏉′欢鍚堝苟鍚勫伐鍏烽泦
if _OPENCLAW_BRIDGE_AVAILABLE:
    TOOL_SCHEMAS.extend(_OPENCLAW_TOOL_SCHEMAS)
if _CLAUDE_AVAILABLE:
    TOOL_SCHEMAS.extend(_CLAUDE_TOOL_SCHEMAS)
if _FILE_TOOLS_AVAILABLE:
    TOOL_SCHEMAS.extend(_FILE_TOOL_SCHEMAS)
# 娉ㄦ剰锛歴earch_tools 宸茶縼绉诲埌鏈嶅姟鍣ㄧ
```

#### JSON-RPC 浜岃繘鍒舵棤缂撳啿璇昏

```python
def _read_line_binary() -> Optional[bytes]:
    """姣忔鍙 1 瀛楄妭鐩村埌鎹㈣锛岄伩鍏?Windows pipe 缂撳啿闂"""
    fd = sys.stdin.fileno()
    chunks = []
    while True:
        ch = os.read(fd, 1)
        if not ch:
            return b"".join(chunks) if chunks else None
        chunks.append(ch)
        if ch == b"\n":
            return b"".join(chunks)
```

#### FailSafe 绱ф€ュ仠姝?
```python
if pyautogui is not None and isinstance(e, pyautogui.FailSafeException):
    return {"error": {"code": -32000, "message": "FailSafe 瑙﹀彂锛氶紶鏍囧湪灞忓箷宸︿笂瑙掞紝宸茬揣鎬ュ仠姝?}}
```

### 12.4 鏂囦欢鎿嶄綔宸ュ叿锛坒ile_tools.py锛?
**鏂囦欢**锛歚legacy/backend/mcp/file_tools.py`锛?411 琛岋級

| 宸ュ叿鍚?| 鍙傛暟 | 浣滅敤 |
|--------|------|------|
| `read_file` | `path`, `max_lines` (default 2000) | 璇诲彇鏂囨湰鏂囦欢锛孶TF-8/GBK 鑷姩妫€娴?|
| `list_directory` | `path` (default ".") | 鍒楀嚭鐩綍鍐呭 |
| `create_file` | `path`, `content` | 鍒涘缓/瑕嗙洊鏂囦欢 |
| `edit_file` | `path`, `old_string`, `new_string` | 鏂囨湰鏇挎崲 |
| `delete_file` | `path`, `confirm` (bool) | 鍒犻櫎锛堜袱姝ョ‘璁わ級 |
| `parse_document` | `file_path`, `backend` (auto/mineru/docling) | 鏂囨。瑙ｆ瀽锛堝绾?fallback锛?|
| `office_cli` | `command`, `workdir` | OfficeCLI 鎿嶄綔 Office 鏂囨。 |

#### 鏂囨。瑙ｆ瀽澶氱骇 fallback

```
0) 绾枃鏈洿鎺ヨ鍙?1) 鏈嶅姟鍣?/hybrid/parse_document锛堟贩鍚堟灦鏋勶紝GPU 瑙ｆ瀽锛?2) 鏈湴闅旂铏氭嫙鐜锛?doc_parser_venv锛?3) 鏈繘绋?MinerU 鈫?docling
4) 杞婚噺绾?fallback锛歱ython-docx / pypdfium2 / pdfplumber
```

#### 璺緞瀹夊叏澶勭悊

```python
def _safe_path(path: str) -> Path:
    """璺緞瑙勮寖鍖?""
    path = path.strip().strip('"').strip("'")
    path = os.path.normpath(path)
    return Path(path).resolve()
```

### 12.5 Claude Code 宸ュ叿锛坈laude_code_tool.py锛?
**鏂囦欢**锛歚legacy/backend/mcp/claude_code_tool.py`锛?432 琛岋級

| 宸ュ叿鍚?| 鍙傛暟 | 浣滅敤 |
|--------|------|------|
| `claude_create_session` | `project_path`, `first_message`, `max_turns`, `timeout` | 鍒涘缓鏂颁細璇濆苟鎵ц鍒濆浠诲姟 |
| `claude_send_message` | `session_id`, `message`, `project_path`, `max_turns`, `timeout` | 鎸佷箙浼氳瘽缁帴 |
| `claude_list_sessions` | `project_path` | 鍒楀嚭鎵€鏈変細璇?|
| `claude_get_session_content` | `session_id`, `project_path`, `limit` | 鑾峰彇浼氳瘽娑堟伅鍘嗗彶 |
| `claude_get_file_changes` | `project_path`, `detail` | 鑾峰彇 git diff |
| `claude_get_active_session` | `project_path` | 鏌ヨ娲昏穬浼氳瘽 |

#### cc-haha CLI 璋冪敤

```python
cmd = [
    bun_path,
    "--preload", str(preload_path.resolve()),
    f"--env-file={env_file.resolve()}",
    str(cli_path.resolve()),
    "-p",                          # print 妯″紡锛堥潪浜や簰锛?    "--dangerously-skip-permissions",
]
if stream:
    cmd.extend(["--output-format", "stream-json", "--verbose"])
else:
    cmd.extend(["--output-format", "json"])
if session_id:
    cmd.extend(["--resume", session_id])
```

#### Anthropic 鍏煎绔偣

```python
env_override = {
    "ANTHROPIC_BASE_URL": "http://127.0.0.1:8001",
    "ANTHROPIC_API_KEY": "password",
    "ANTHROPIC_MODEL": "qwythos",
    # ... 鏀寔 Haiku/Sonnet/Opus 鍏ㄩ儴鏄犲皠鍒板悓涓€妯″瀷
}
```

#### 瓒呮椂鍒嗙骇

```python
_DEFAULT_CLAUDE_TIMEOUT = int(os.environ.get("CLAUDE_CODE_TIMEOUT", "1200"))  # 20 鍒嗛挓
_CLAUDE_TIMEOUT_CAP = 1800  # 纭笂闄?30 鍒嗛挓
```

### 12.6 娴忚鍣ㄨ嚜鍔ㄥ寲宸ュ叿锛坆rowser_use_tool.py锛?
**鏂囦欢**锛歚legacy/backend/mcp/browser_use_tool.py`锛?38 琛岋級

| 宸ュ叿鍚?| 鍙傛暟 | 浣滅敤 |
|--------|------|------|
| `browser_use_run_task` | `task`, `start_url`, `max_steps`, `headless`, `timeout_seconds` | AI 鑷富鎿嶄綔娴忚鍣?|
| `browser_use_quick_extract` | `url`, `query`, `max_steps`, `headless` | 蹇€熸彁鍙栧唴瀹?|

#### Python 瑙ｉ噴鍣ㄦ帰娴嬮『搴?
```
1. 鐜鍙橀噺 BROWSER_USE_PYTHON
2. 褰撳墠 Python锛坰ys.executable锛?3. 鍊欓€夎矾寰勫垪琛紙Python312 鈫?Python311 鈫?Anaconda锛?4. PATH 涓殑 python3.12 / python3.11 / python.exe
```

#### 鏍规嵁 max_steps 鑷姩鎺ㄦ柇瓒呮椂

```python
if max_steps <= 20:
    inferred_timeout = 300
elif max_steps <= 50:
    inferred_timeout = 600
elif max_steps <= 100:
    inferred_timeout = 900
else:
    inferred_timeout = 1800
```

### 12.7 UI-TARS 鎵ц鍣紙ui_tars_executor.py锛?
**鏂囦欢**锛歚legacy/backend/mcp/ui_tars_executor.py`锛?51 琛岋級

#### 娣峰悎鏋舵瀯

- 鎺ㄧ悊鍦ㄦ湇鍔″櫒锛圥OST /hybrid/ui_tars_infer锛屽埄鐢ㄦ湇鍔″櫒 GPU + UI-TARS 妯″瀷锛?- 鎴浘鍜屽姩浣滄墽琛屽湪瀹㈡埛绔紙pyautogui 鎺у埗鏈満閿紶锛?- 鏈嶅姟鍣ㄨ嚜鍔ㄥ鐞嗘ā鍨嬪垏鎹紙qwen3.6 鈫?ui-tars 鈫?qwen3.6锛?
#### 鏀寔鐨勫姩浣?
```
click / left_double / right_single / drag / hotkey / type / scroll / wait / finished
```

#### 鍧愭爣鏍煎紡澶氬吋瀹?
鏀寔 4 绉嶅潗鏍囨牸寮忥細
- `<point>x y</point>`锛圲I-TARS 鏍囧噯锛?- `<point>x,y</point>`锛堥€楀彿鍒嗛殧锛?- `<|box_start|>(x,y)<|box_end|>`锛坆ox 鏍煎紡锛?- `(x, y)` / `(x, y, w, h)`锛堟櫘閫氭嫭鍙凤級

#### FailSafe 绱ф€ュ仠姝?
榧犳爣绉诲埌灞忓箷宸︿笂瑙掕Е鍙?`pyautogui.FailSafeException`锛岀珛鍗冲仠姝㈠悗缁姩浣溿€?
### 12.8 闊充箰宸ュ叿锛坢usic_tools.py锛?
**鏂囦欢**锛歚legacy/backend/mcp/music_tools.py`锛?188 琛岋級

| 宸ュ叿鍚?| 鍙傛暟 | 浣滅敤 |
|--------|------|------|
| `search_music` | `keyword`, `source` | 鎼滅储姝屾洸锛堝骞冲彴鑱氬悎锛?|
| `play_music` | `keyword` / `song_id`+`source`+`name`+`artist` | 鎾斁姝屾洸 |
| `stop_music` | 锛堟棤锛?| 鍋滄鎾斁 |
| `pause_music` | 锛堟棤锛?| 鏆傚仠鎾斁 |
| `resume_music` | 锛堟棤锛?| 缁х画鎾斁 |
| `seek_music` | `time` | 璺宠浆鍒版寚瀹氭椂闂?|
| `play_next` | 锛堟棤锛?| 涓嬩竴棣?|
| `play_prev` | 锛堟棤锛?| 涓婁竴棣?|
| `create_playlist` | `name` | 鍒涘缓姝屽崟 |
| `list_playlists` | 锛堟棤锛?| 鍒楀嚭鎵€鏈夋瓕鍗?|
| `add_to_playlist` | `playlist_id`, `song_id`, `source`, `name`, `artist`, `duration` | 娣诲姞鍒版瓕鍗?|
| `list_playlist_songs` | `playlist_id` | 鍒楀嚭姝屽崟姝屾洸 |
| `set_play_mode` | `mode` (sequence/single/list) | 璁剧疆鎾斁妯″紡 |
| `get_play_status` | 锛堟棤锛?| 鑾峰彇鎾斁鐘舵€?|

#### 鍙屾湇鍔℃灦鏋?
```python
MUSIC_GO_API = "http://127.0.0.1:9090/music"      # Go 鍚庣锛堟悳绱?涓嬭浇/姝屽崟锛?MUSIC_CONTROL_API = "http://127.0.0.1:9091"        # Electron 鎾斁鎺у埗锛圛PC 杞彂锛?```

### 12.9 鎼滅储宸ュ叿锛坰earch_tools.py锛?
**鏂囦欢**锛歚legacy/backend/mcp/search_tools.py`锛?13 琛岋級

| 宸ュ叿鍚?| 鍙傛暟 | 浣滅敤 |
|--------|------|------|
| `web_search` | `query`, `categories`, `language`, `time_range`, `max_results` | SearXNG 鍏冩悳绱?|

**娉ㄦ剰**锛歚web_search` 宸茶縼绉诲埌鏈嶅姟鍣ㄧ锛岀敱鏈嶅姟鍣ㄧ殑 `/chat/action` tool_executor 鏈湴澶勭悊锛屼笉閫氳繃 WebSocket 鍥炶皟鍒板鎴风銆?
### 12.10 鏂囨。瑙ｆ瀽锛坉ocument_parser.py锛?
**鏂囦欢**锛歚legacy/backend/mcp/document_parser.py`锛?13 琛岋級

浣滀负澶栭儴鍏ュ彛琚?`file_tools.py` 浠ュ瓙杩涚▼鏂瑰紡璋冪敤锛岃繍琛屽湪鎷ユ湁 docling/MinerU 渚濊禆鐨?Python 瑙ｉ噴鍣ㄤ腑銆?
#### 瑙ｆ瀽 fallback 閾?
```
1. MinerU锛圙PU 鍔犻€燂紝PDF/DOCX/PPTX 绛夛級
2. docling锛圥ython API锛?3. 杞婚噺绾?fallback锛堟寜鏂囦欢绫诲瀷锛夛細
   - .docx 鈫?python-docx
   - .pdf 鈫?pypdfium2 鈫?pdfplumber
   - .pptx 鈫?python-pptx
   - .xlsx 鈫?openpyxl
```

### 12.11 宸ュ叿鎬绘暟缁熻

| 宸ュ叿闆?| 鏁伴噺 | 璇存槑 |
|--------|------|------|
| 鏍稿績宸ュ叿 | 3 | screenshot, execute_action, execute_command |
| OpenClaw 宸ュ叿 | 1 | openclaw_chat |
| Claude Code 宸ュ叿 | 6 | claude_create_session, claude_send_message, ... |
| 鏂囦欢鎿嶄綔宸ュ叿 | 7 | read_file, list_directory, create_file, edit_file, delete_file, parse_document, office_cli |
| Browser-Use 宸ュ叿 | 2 | browser_use_run_task, browser_use_quick_extract |
| 闊充箰宸ュ叿 | 14 | search_music, play_music, ... |
| load_skill 宸ュ叿 | 1 | 鏈湴澶勭悊锛屼笉缁忚繃 MCP |
| **鍚堣** | **34** | 瀹㈡埛绔敞鍐岀殑宸ュ叿 |

---

## 13. Skill 鎶€鑳界郴缁?
### 13.1 姒傝堪

**鏂囦欢**锛歚legacy/backend/skill/skill_loader.py`锛?91 琛岋級

Skill 绯荤粺浣跨敤 Markdown 鏂囦欢鎻忚堪宸ュ叿浣跨敤瑙勫垯锛孡LM 閫氳繃 `load_skill("skill_name")` 宸ュ叿鎸夐渶鍔犺浇鎶€鑳藉唴瀹瑰埌褰撳墠瀵硅瘽涓婁笅鏂囥€?
### 13.2 鎶€鑳芥枃浠剁洰褰?
```
legacy/skill/
鈹溾攢鈹€ Claude浠ｇ爜鍔╂墜.md
鈹溾攢鈹€ GUI鎿嶄綔.md
鈹溾攢鈹€ OpenClaw鍔╂墜.md
鈹溾攢鈹€ 浠诲姟缂栨帓.md
鈹溾攢鈹€ 瀛怉gent.md
鈹溾攢鈹€ 鏂囦欢鎿嶄綔.md
鈹溾攢鈹€ 娴忚鍣ㄦ搷浣?md
鈹溾攢鈹€ 缁堢鍛戒护.md
鈹溾攢鈹€ 鑱旂綉鎼滅储.md
鈹斺攢鈹€ 闊充箰鎺у埗.md
```

### 13.3 鎶€鑳芥弿杩版彁鍙?
4 绾х瓥鐣ユ彁鍙栨妧鑳界畝鐭弿杩帮細

1. YAML frontmatter 涓殑 `description:` 瀛楁
2. H1 鏍囬鍚庣殑绗竴娈甸潪绌洪潪鏍囬鏂囨湰
3. 宸ュ叿娓呭崟琛ㄦ牸涓殑宸ュ叿鍚嶅垪琛?4. 鍏滃簳锛氳繑鍥炴枃浠跺悕锛坰tem锛?
### 13.4 璺緞绌胯秺闃叉姢

```python
def load_skill(name: str) -> Optional[str]:
    """鍔犺浇鎶€鑳芥枃浠跺畬鏁村唴瀹?""
    safe_name = Path(name).name  # 闃叉璺緞绌胯秺
    skill_path = skill_dir / f"{safe_name}.md"

    if not skill_path.exists():
        # 澶у皬鍐欎笉鏁忔劅鍥為€€
        for f in skill_dir.glob("*.md"):
            if f.stem.lower() == safe_name.lower():
                return f.read_text(encoding="utf-8")
        return None

    return skill_path.read_text(encoding="utf-8")
```

### 13.5 涓ょ骇缂撳瓨

- `_skill_desc_cache`锛氭妧鑳芥弿杩扮紦瀛橈紙閬垮厤姣忔閲嶈鏂囦欢锛?- `_skill_list_cache`锛氭妧鑳藉垪琛ㄦ枃鏈紦瀛橈紙閬垮厤姣忔鎵弿鐩綍锛?
### 13.6 绯荤粺鎻愮ず璇嶅姞杞?
**鏂囦欢**锛歚legacy/backend/prompts/system_prompt.py`锛?0 琛岋級

绯荤粺鎻愮ず璇嶅洓娈靛紡鎷兼帴锛?
```
1. 瀵硅瘽鎸囦护鍓嶇紑锛氱嫄濞樺コ浠嗕汉璁?+ 鎶€鑳芥満鍒惰鏄?2. IDENTITY.md锛堣韩浠借瀹氾紝蹇呴』瀛樺湪锛?3. NOTES.md锛堣鍒欑瑪璁帮紝鍙€夛級
4. 鑷姩鐢熸垚鐨勬妧鑳藉垪琛紙浠?skill/ 鐩綍鎵弿锛?```

#### 鎶€鑳芥満鍒惰鏄?
```
- 涓讳汉瑕佹眰鎿嶄綔鐢佃剳 鈫?鍔犺浇鐩稿叧妗岄潰鎿嶄綔鎶€鑳?- 鏅€氳亰澶?闂€?鎯呮劅浜ゆ祦/鐭ヨ瘑闂瓟 鈫?涓嶉渶瑕佸姞杞芥妧鑳?- 涓嶈鍑蹇嗕娇鐢ㄥ伐鍏凤紝蹇呴』鍏堝姞杞藉搴旀妧鑳?- 鍚屼竴涓妧鑳藉湪鍚屼竴杞璇濅腑鍙渶鍔犺浇涓€娆?```

#### 缂撳瓨涓庣儹閲嶈浇

```python
_system_prompt_cache: str | None = None

def get_system_prompt() -> str:
    global _system_prompt_cache
    if _system_prompt_cache is None:
        _system_prompt_cache = load_system_prompt()
    return _system_prompt_cache

def reload_system_prompt() -> str:
    global _system_prompt_cache
    _system_prompt_cache = None
    reload_skill_list()  # 鍚屾椂鍒锋柊鎶€鑳藉垪琛ㄧ紦瀛?    return get_system_prompt()
```

---

## 14. 璁板繂绯荤粺锛堝鎴风锛?
### 14.1 姒傝堪

瀹㈡埛绔蹇嗙郴缁熷熀浜?ChromaDB + BAAI/bge-m3 鍚戦噺鏁版嵁搴擄紝鎻愪緵闀挎湡璁板繂鐨勫瓨鍌ㄣ€佹绱㈠拰鍚屾鑳藉姏銆?
### 14.2 MemoryManager

**鏂囦欢**锛歚legacy/backend/memory/memory_manager.py`锛?97 琛岋級

```python
class MemoryManager:
    """璁板繂绠＄悊鍣ㄥ崟渚嬶紙鍙岄噸妫€鏌ラ攣锛?""

    def search_relevant(self, query: str, top_k: int = None) -> List[Dict]:
        """妫€绱㈢浉鍏宠蹇嗗苟鎸夌被鍨嬪姞鏉冩帓搴?""
        results = vector_store.query(query_text=query, top_k=top_k)
        weights = config.memory.type_weights
        for m in results:
            m["weighted_score"] = m["similarity"] * weights.get(m["type"], 1.0)
        results.sort(key=lambda x: x["weighted_score"], reverse=True)
        return results

    def format_memories_for_context(self, memories: List[Dict]) -> str:
        """鎶婃绱㈠埌鐨勮蹇嗘牸寮忓寲涓?system prompt 娉ㄥ叆鏂囨湰銆?""
        if not memories:
            return ""
        lines = ["[闀挎湡璁板繂] 浠ヤ笅鏄笌浣犵浉鍏崇殑鍘嗗彶璁板繂锛屼緵浣犲弬鑰冿細"]
        for m in memories[:10]:  # 鏈€澶氭敞鍏?10 鏉★紝閬垮厤涓婁笅鏂囪繃闀?            mem_type = m.get("type", "unknown")
            content = m.get("content", "")[:200]
            score = m.get("weighted_score", 0)
            lines.append(f"  - [{mem_type}] {content} (鐩稿叧搴? {score:.2f})")
        return "\n".join(lines)

    def get_memory_context(self, query: str) -> str:
        """瀵瑰鏆撮湶鐨勬帴鍙ｏ細妫€绱?+ 鏍煎紡鍖栵紝渚?LLM 瀹㈡埛绔皟鐢ㄣ€?""
        if not config.memory.enabled:
            return ""
        try:
            memories = self.search_relevant(query, top_k=config.memory.top_k)
            return self.format_memories_for_context(memories)
        except Exception as e:
            logger.warning(f"[Memory] 妫€绱㈠け璐ワ紝闄嶇骇涓虹┖涓婁笅鏂? {type(e).__name__}: {e}")
            return ""
```

**鍏抽敭鏂规硶璇存槑**锛?
| 鏂规硶 | 鍔熻兘 | 澶囨敞 |
|------|------|------|
| `search_relevant(query, top_k)` | 妫€绱?+ 鎸夌被鍨嬪姞鏉冩帓搴?| 鏉冮噸鏉ヨ嚜 `config.memory.type_weights` |
| `format_memories_for_context(memories)` | 鏍煎紡鍖栦负 system 娉ㄥ叆鏂囨湰 | 鏈€澶?10 鏉★紝姣忔潯鎴?200 瀛楃 |
| `get_memory_context(query)` | 妫€绱?+ 鏍煎紡鍖栵紙瀵瑰鎺ュ彛锛?| 澶辫触鏃堕檷绾ц繑鍥炵┖瀛楃涓?|

### 14.3 VectorStore锛圕hromaDB 鍚戦噺瀛樺偍锛?
**鏂囦欢**锛歚legacy/backend/memory/vector_store.py`锛?04 琛岋級

```python
class VectorStore:
    """ChromaDB 鍚戦噺瀛樺偍灏佽"""

    def __init__(self):
        self._client = None       # ChromaDB 鎸佷箙鍖栧鎴风
        self._collection = None   # 榛樿 collection
        self._embedding = None    # EmbeddingHelper 瀹炰緥

    def _ensure_initialized(self):
        """寤惰繜鍒濆鍖栵紙棣栨鏌ヨ鏃跺姞杞斤級"""
        if self._client is None:
            persist_dir = backend_dir / "data" / "chromadb"
            self._client = chromadb.PersistentClient(path=str(persist_dir))
            self._collection = self._client.get_or_create_collection(
                name="crowl_memories",
                metadata={"hnsw:space": "cosine"}
            )
            self._embedding = get_embedding_helper()

    def add(self, texts: List[str], metadatas: List[Dict], ids: List[str]):
        """鎵归噺鎻掑叆璁板繂鍚戦噺"""
        self._ensure_initialized()
        embeddings = self._embedding.embed_texts(texts)
        self._collection.add(embeddings=embeddings, documents=texts,
                             metadatas=metadatas, ids=ids)

    def query(self, query_text: str, top_k: int = 5) -> List[Dict]:
        """鐩镐技搴︽绱?""
        self._ensure_initialized()
        query_embedding = self._embedding.embed_text(query_text)
        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"]
        )
        # 杞崲涓虹粺涓€鏍煎紡锛宻imilarity = 1 - distance锛坈osine锛?        ...
```

**鍏抽敭鍙傛暟**锛?
- 鎸佷箙鍖栫洰褰曪細`backend/data/chromadb/`
- Collection 鍚嶇О锛歚crowl_memories`
- 璺濈搴﹂噺锛歚cosine`锛圚NSW 绱㈠紩锛?- 宓屽叆缁村害锛?024锛圔AAI/bge-m3锛?- `similarity = 1.0 - distance`锛堜綑寮﹁窛绂昏浆鐩镐技搴︼級

### 14.4 EmbeddingHelper锛圔AAI/bge-m3 宓屽叆锛?
**鏂囦欢**锛歚legacy/backend/memory/embedding_helper.py`锛?52 琛岋級

```python
class EmbeddingHelper:
    """BAAI/bge-m3 宓屽叆妯″瀷灏佽锛?024 缁达紝澶氳瑷€锛?""

    def __init__(self):
        self._model = None
        self._dim = 1024

    def _ensure_model(self):
        if self._model is None:
            # HF 闀滃儚棰勮缃紙鍥藉唴鍙嬪ソ锛?            os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
            from FlagEmbedding import BGEM3FlagModel
            model_path = backend_dir / "data" / "embedding_model"
            self._model = BGEM3FlagModel(
                str(model_path),
                use_fp16=True,
                trust_remote_code=True
            )

    def embed_text(self, text: str) -> List[float]:
        """鍗曟枃鏈祵鍏?""
        self._ensure_model()
        embedding = self._model.encode(text, return_dense=True)["dense_vecs"]
        return embedding.tolist()

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """鎵归噺鏂囨湰宓屽叆"""
        self._ensure_model()
        embeddings = self._model.encode(texts, return_dense=True)["dense_vecs"]
        return embeddings.tolist()
```

**鍏抽敭鍙傛暟**锛?
- 妯″瀷锛歚BAAI/bge-m3`锛?024 缁达紝鏀寔 100+ 璇█锛宒ense/sparse/colbert锛?- 鏈湴璺緞锛歚backend/data/embedding_model/`锛坔f-mirror.com 涓嬭浇锛屾帓闄?ONNX 鏉冮噸锛?- `use_fp16=True`锛堝崐绮惧害鎺ㄧ悊锛岃妭鐪佸唴瀛橈級
- `trust_remote_code=True`锛坆ge 绯诲垪蹇呴渶锛?- 鎵归噺缂栫爜鏃惰嚜鍔ㄥ垎鎵癸紙batch_size=12锛?
### 14.5 璁板繂鎻愬彇涓庡悓姝?
瀹㈡埛绔湪姣忚疆瀵硅瘽缁撴潫鍚庯紝鍚庡彴绾跨▼寮傛瑙﹀彂璁板繂鎻愬彇锛堜笉闃诲涓绘祦绋嬶級銆傛彁鍙栨祦绋嬶細

1. 鏋勯€?LLM 璋冪敤鍣紙璺熼殢褰撳墠娲昏穬鍚庣锛氳繙绋嬪彲鐢ㄦ椂鐢ㄨ繙绋嬶紝鍚﹀垯鏈湴鍏滃簳锛?2. 璋冪敤 `memory_manager.extract_memories(user_message, assistant_reply)`
3. 鎻愬彇鍑虹殑璁板繂缁忓幓閲嶅悗鍐欏叆 ChromaDB
4. 澶辫触鏃朵粎鎵撳嵃璀﹀憡锛屼笉褰卞搷瀵硅瘽

**璁板繂绫诲瀷鏉冮噸**锛坄config.memory.type_weights`锛夛細

| 绫诲瀷 | 鏉冮噸 | 璇存槑 |
|------|------|------|
| semantic | 1.0 | 浜嬪疄鎬ц蹇嗭紙鍋忓ソ銆佽韩浠姐€佷範鎯級 |
| episodic | 0.8 | 浜嬩欢鎬ц蹇嗭紙瀵硅瘽涓彂鐢熺殑浜嬶級 |
| summary | 0.6 | 鎽樿鎬ц蹇嗭紙瀵硅瘽鎬荤粨锛?|

### 14.6 涓婁笅鏂囧帇缂╀笌璁板繂鐨勫崗鍚?
褰撳璇濆巻鍙茶繃闀挎椂锛宍_compress_messages` 浼氬厛鍘嬬缉 tool 缁撴灉鍜屾€濊€冭繃绋嬶紝浣?*璁板繂涓婁笅鏂囦笉浼氳鍘嬬缉**锛堝畠鏄?system prompt 鐨勪竴閮ㄥ垎锛屼繚鎸佸畬鏁达級銆傝繖鏍疯璁＄殑鍘熷洜锛?
1. 璁板繂宸茬粡杩囨绱㈢瓫閫夛紝鍙湁 top_k 鏉★紙榛樿 5 鏉★級
2. 姣忔潯璁板繂鎴柇涓?200 瀛楃锛屾€婚暱搴﹀彲鎺?3. 璁板繂鏄珮瀵嗗害淇℃伅锛屽帇缂╀細涓㈠け鍏抽敭浜嬪疄

---

## 15. 闊抽涓庤闊崇郴缁?
### 15.1 妯″潡姒傝

**鐩綍**锛歚legacy/backend/audio/`

| 鏂囦欢 | 琛屾暟 | 鐢ㄩ€?|
|------|------|------|
| `__init__.py` | 1 | 鍖呭垵濮嬪寲 |
| `player.py` | 37 | 闊抽鎾斁鍣紙sounddevice + soundfile锛?|
| `recorder.py` | 57 | 楹﹀厠椋庡綍闊冲櫒锛坰ounddevice锛?|

### 15.2 AudioPlayer

**鏂囦欢**锛歚legacy/backend/audio/player.py`锛?7 琛岋級

```python
class AudioPlayer:
    """闊抽鎾斁鍣紝鍩轰簬 sounddevice + soundfile"""

    def __init__(self):
        self.playing: bool = False

    def play(self, audio_data: np.ndarray, sample_rate: int = 24000,
             blocking: bool = True):
        """鎾斁 numpy 鏁扮粍闊抽銆?        - sample_rate 榛樿 24000锛堜笌 ChatTTS 杈撳嚭涓€鑷达級
        - 鑷姩杞负 float32
        - blocking=True 鏃?sd.wait() 绛夊緟瀹屾垚
        """
        if audio_data.dtype != np.float32:
            audio_data = audio_data.astype(np.float32)
        self.playing = True
        sd.play(audio_data, sample_rate)
        if blocking:
            sd.wait()
        self.playing = False

    def play_file(self, file_path: str, blocking: bool = True):
        """鎾斁闊抽鏂囦欢锛堥€氳繃 soundfile 璇诲彇锛?""
        data, sr = sf.read(file_path, dtype=np.float32)
        self.play(data, sr, blocking)

    def stop(self):
        """绔嬪嵆鍋滄鎾斁"""
        sd.stop()
        self.playing = False

# 鍏ㄥ眬鍗曚緥
player = AudioPlayer()
```

**鍏抽敭璁捐**锛?
- 榛樿閲囨牱鐜?**24000 Hz**锛堜笌 ChatTTS 杈撳嚭涓€鑷达紝鏃犻渶閲嶉噰鏍凤級
- `blocking=True` 鍚屾鎾斁锛圱TS 鍚堟垚鍚庣瓑寰呮挱鏀惧畬鎴愭墠杩斿洖锛?- 鏃犵嫭绔嬮煶閲忔帶鍒讹紙渚濊禆绯荤粺闊抽噺锛?- `click_button.ogg` 绛夐煶鏁堢敱鍓嶇锛圗lectron锛夌洿鎺ヨ皟鐢?assets 璧勬簮锛屼笉缁忚繃鍚庣

### 15.3 AudioRecorder

**鏂囦欢**锛歚legacy/backend/audio/recorder.py`锛?7 琛岋級

```python
class AudioRecorder:
    """楹﹀厠椋庡綍闊冲櫒"""

    def __init__(self, sample_rate: int = 16000, channels: int = 1):
        self.sample_rate = config.sample_rate  # 16000
        self.channels = config.channels        # 1锛堝崟澹伴亾锛?
    def record(self, duration: float = 10.0) -> np.ndarray:
        """鍚屾褰曞埗鎸囧畾鏃堕暱鐨勯煶棰?""
        frames = int(duration * self.sample_rate)
        audio = sd.rec(frames, samplerate=self.sample_rate,
                       channels=self.channels, dtype="float32")
        sd.wait()
        return audio

    def record_to_file(self, output_path: str, duration: float = 10.0) -> str:
        """褰曞埗骞朵繚瀛樺埌鏂囦欢"""
        audio = self.record(duration)
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        sf.write(output_path, audio, self.sample_rate)
        return output_path

    def stop(self):
        sd.stop()

# 鍏ㄥ眬鍗曚緥
recorder = AudioRecorder(sample_rate=config.sample_rate, channels=config.channels)
```

**鍏抽敭鍙傛暟**锛?
| 鍙傛暟 | 鍊?| 璇存槑 |
|------|-----|------|
| `sample_rate` | 16000 | Whisper STT 瑕佹眰鐨勯噰鏍风巼 |
| `channels` | 1 | 鍗曞０閬擄紙璇煶璇嗗埆鏃犻渶绔嬩綋澹帮級 |
| `dtype` | float32 | sounddevice 鍐呴儴鏍煎紡 |

### 15.4 闊抽閾捐矾鎬昏

```
楹﹀厠椋庤緭鍏?                             闊抽杈撳嚭
鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€                            鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
16kHz / 鍗曞０閬?/ float32                24kHz / 鍗曞０閬?/ float32
     鈹?                                     鈻?     鈻?                                     鈹?鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?                       鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?鈹?AudioRecorder鈹? 鈫?鍞ら啋璇?鍛戒护褰曢煶       鈹?AudioPlayer鈹?鈫?TTS 鍚堟垚/闊虫晥鎾斁
鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹€鈹?                       鈹斺攢鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹?       鈹?                                   鈹?       鈻?                                   鈹?鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?                            鈹?鈹?WakeWordDetector (VAD 鍒嗘)                鈹?鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹€鈹?                            鈹?       鈹?                                   鈹?       鈻?                                   鈹?鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?                            鈹?鈹?WhisperSTT   鈹? 鈫?faster-whisper          鈹?鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹€鈹?                            鈹?       鈹?                                   鈹?       鈻?                                   鈹?   鏂囨湰 鈫?LLM 鈫?鍥炲鏂囨湰 鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈻?ChatTTSEngine
                                                 鈹?                                                 鈻?                                           np.ndarray (24kHz)
```

### 15.5 闊虫晥绯荤粺

鍓嶇锛圗lectron Renderer锛夌洿鎺ラ€氳繃 HTML5 Audio API 鎾斁闊虫晥锛?
- **鎸夐挳鐐瑰嚮闊虫晥**锛歚legacy/assets/click_button.ogg`
  - 鎸変笅鎾斁涓€娆★紝閲婃斁鎾斁涓€娆?  - 闂撮殧 < 0.5s 鏃朵粎鎾斁鎸変笅闊虫晥锛堥伩鍏嶈繛鍑诲櫔闊筹級
- **绐楀彛鍏抽棴闊虫晥**锛氬叧闂獥鍙ｆ椂鎾斁
- **MCP 鐘舵€佺伅**锛氭ā鍨嬭皟鐢ㄥ伐鍏锋椂缁胯壊鍛煎惛鍔ㄧ敾锛堥潪闊虫晥锛?
闊虫晥鐢?`legacy/click-sound.js` 缁熶竴绠＄悊锛屽湪 `index.html`銆乣chat.html`銆乣intro.html`銆乣settings.html`銆乣monitor.html` 涓紩鍏ャ€?
---

## 16. 鍞ら啋璇嶇郴缁?
### 16.1 妯″潡姒傝

**鐩綍**锛歚legacy/backend/wake_word/`

| 鏂囦欢 | 琛屾暟 | 鐢ㄩ€?|
|------|------|------|
| `__init__.py` | 11 | 鍖呮枃妗ｅ瓧绗︿覆 |
| `wake_detector.py` | 406 | 鍞ら啋璇嶆娴嬪櫒锛圴AD + Whisper锛?|
| `command_recorder.py` | 212 | 鍛戒护褰曢煶鍣紙鍞ら啋鍚庡綍闊筹級 |

### 16.2 璁捐鐞嗗康

鍞ら啋璇嶆娴嬮噰鐢?**鏈湴闆跺欢杩?* 鏂规锛?
1. **WebRTC VAD** 瀹炴椂妫€娴嬭闊虫锛?0ms 甯х骇妫€娴嬶紝闆跺欢杩燂級
2. **faster-whisper** 璇嗗埆璇煶娈垫枃鏈紙澶嶇敤鍏ㄥ眬 STT 瀹炰緥锛?3. **鍙樹綋鍖归厤**锛氶櫎绮剧‘鍖归厤澶栵紝鏀寔杩戦煶鍙樹綋瀹归敊锛堝"灏忕硦閲?锛?4. **鏅鸿兘鍒囨崲**锛氬璇?鎬濊€?TTS 鎾斁鏃惰嚜鍔ㄦ殏鍋滄娴嬶紝閬垮厤鑷敜閱?5. **鍥炲０鎶戝埗**锛歍TS 缁撴潫鍚庡欢杩熶竴娈垫椂闂存墠鎭㈠妫€娴?
### 16.3 WakeWordDetector

**鏂囦欢**锛歚legacy/backend/wake_word/wake_detector.py`锛?06 琛岋級

```python
class WakeWordDetector:
    """鍞ら啋璇嶆娴嬪櫒锛圴AD + Whisper + 鍙樹綋鍖归厤锛?""

    def __init__(self, on_wake: Callable[[str], None] = None,
                 on_status: Callable[[str, dict], None] = None):
        self._on_wake = on_wake
        self._on_status = on_status
        self._running = False
        self._paused = False
        self._is_playing_tts = False
        self._tts_end_time = 0.0

        # VAD 閰嶇疆
        cfg = config.wake_word
        self._vad = webrtcvad.Vad(cfg.vad_aggressiveness)  # 0-3
        self._frame_size = int(config.sample_rate * cfg.vad_frame_ms / 1000)  # 480 samples
        self._frame_bytes = self._frame_size * 2  # 960 bytes (int16)

        # 鐘舵€佹満
        self._in_speech = False
        self._speech_buffer = []
        self._speech_start_time = 0
        self._silence_start_time = 0

        # 缁熻
        self._stats = {
            "frames_processed": 0,
            "speech_segments": 0,
            "wake_detected": 0,
            "false_wakes": 0,
            "start_time": 0
        }

        # 闊抽闃熷垪锛堢敓浜ц€?娑堣垂鑰呮ā寮忥級
        self._audio_queue = queue.Queue(maxsize=100)
        # Whisper 寤惰繜鍔犺浇
        self._whisper = None
        self._whisper_loading = False
```

### 16.4 鍏抽敭閰嶇疆鍙傛暟

鏉ヨ嚜 `config.wake_word`锛?
| 鍙傛暟 | 榛樿鍊?| 璇存槑 |
|------|--------|------|
| `wake_word` | "Crowl" | 涓诲敜閱掕瘝 |
| `wake_word_variants` | | 瀹归敊鍙樹綋锛? 涓級 |
| `vad_aggressiveness` | 3 | WebRTC VAD 渚电暐鎬э紙0=鏈€瀹芥澗, 3=鏈€涓ユ牸锛?|
| `vad_frame_ms` | 30 | VAD 甯ф椂闀匡紙ms锛夛紝瀵瑰簲 480 samples @16kHz |
| `echo_suppress_ms` | 1000 | TTS 缁撴潫鍚庡洖澹版姂鍒舵椂闀匡紙ms锛?|
| `silence_ms_to_end` | 700 | 杩炵画闈欓煶澶氫箙璁や负璇磋瘽缁撴潫锛坢s锛?|
| `max_speech_ms` | 5000 | 鏈€闀胯闊虫锛岃秴鏃跺己鍒舵埅鏂紙ms锛?|
| `min_speech_ms` | 300 | 鏈€鐭闊虫锛岀煭浜庢瑙嗕负鍣０锛坢s锛?|
| `wake_whisper_language` | "zh" | Whisper 璇嗗埆璇█ |
| `wake_whisper_beam_size` | 5 | Whisper beam_size |

### 16.5 妫€娴嬫祦绋?
```
sd.InputStream (int16, blocksize=480)
        鈹?        鈻?_audio_callback 鈫?_audio_queue (maxsize=100)
        鈹?        鈻?_process_loop (瀹堟姢绾跨▼)
        鈹?   鈹屸攢鈹€鈹€鈹€鈹粹攢鈹€鈹€鈹€鈹?   鈹?妫€鏌ユ殏鍋? 鈹傗攢鈹€Yes鈹€鈹€鈻?璺宠繃甯?   鈹斺攢鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹?        鈹?No
        鈻?   _process_frame(frame):
   1. 杞负 int16 bytes
   2. 楠岃瘉甯ч暱 == 960 bytes
   3. webrtcvad.is_speech(bytes, 16000)
   4. 鐘舵€佹満绠＄悊:
      - 闈炶闊?鈫?璇煶: 寮€濮?speech_buffer
      - 璇煶 鈫?闈欓煶: 绱Н silence
      - silence > 700ms 鎴?speech > 5000ms: _finalize_speech_segment()
        鈹?        鈻?_finalize_speech_segment():
   1. np.concatenate(speech_buffer)
   2. 娈甸暱 < 300ms 鈫?涓㈠純锛堝櫔澹帮級
   3. Whisper 鏈氨缁?鈫?璺宠繃
   4. int16 鈫?float32 (/ 32768.0)
   5. whisper.transcribe(audio, language="zh", beam_size=5, vad_filter=False)
      鈥?宸茬敤 WebRTC VAD锛屽叧闂?Whisper 鍐呯疆 VAD
   6. _match_wake_word(text):
      - lowercase + 鍘绘爣鐐?      - 閬嶅巻 variants 瀛愪覆鍖归厤
   7. 鍛戒腑 鈫?stats["wake_detected"]++
            鈫?emit "wakeword_detected"
            鈫?on_wake(matched_variant)
            鈫?pause("wake_detected_waiting_command")
   8. 鏈懡涓絾鍚?variants[0] 鈫?false_wakes++
```

### 16.6 鏅鸿兘鏆傚仠涓庡洖澹版姂鍒?
```python
def set_tts_playing(self, playing: bool):
    """TTS 鎾斁鐘舵€佸彉鏇撮€氱煡"""
    if playing:
        self.pause("tts_playing")  # 绔嬪嵆鏆傚仠妫€娴?    else:
        self._tts_end_time = time.time()  # 璁板綍 TTS 缁撴潫鏃堕棿

def _process_loop(self):
    while self._running:
        frame = self._audio_queue.get(timeout=1.0)
        # 鍥炲０鎶戝埗锛歍TS 缁撴潫鍚?echo_suppress_ms 鍐呬粛璺宠繃
        if self._is_playing_tts:
            continue
        if time.time() - self._tts_end_time < echo_suppress_ms / 1000:
            continue
        self._process_frame(frame)
```

**鏆傚仠鍦烘櫙**锛?
| 鍦烘櫙 | 鏆傚仠鍘熷洜 | 鎭㈠鏉′欢 |
|------|---------|---------|
| TTS 鎾斁涓?| 閬垮厤鎵０鍣ㄥ０闊宠Е鍙戝敜閱?| TTS 缁撴潫 + 鍥炲０鎶戝埗绐楀彛 |
| LLM 鎬濊€冧腑 | 閬垮厤璇Е鍙?| 鎬濊€冨畬鎴?|
| 鍞ら啋鍚庣瓑寰呭懡浠?| 閬垮厤閲嶅鍞ら啋 | 鍛戒护褰曢煶瀹屾垚 |
| 瀵硅瘽杩涜涓?| 閬垮厤鐢ㄦ埛璇煶琚璇嗗埆涓哄敜閱?| 瀵硅瘽缁撴潫 |

### 16.7 CommandRecorder

**鏂囦欢**锛歚legacy/backend/wake_word/command_recorder.py`锛?12 琛岋級

鍞ら啋鍚庣殑鍛戒护褰曢煶鍣紝浣跨敤 **VAD 鑷姩鎺у埗褰曢煶璧锋**锛堥潪鍥哄畾鏃堕暱锛夛細

```python
class CommandRecorder:
    """鍞ら啋鍚庡懡浠ゅ綍闊冲櫒锛圴AD 鑷姩鎺у埗璧锋锛?""

    def __init__(self, on_complete: Callable[[np.ndarray, float], None] = None):
        self._on_complete = on_complete
        # 閰嶇疆鏉ヨ嚜 config.wake_word
        # command_max_ms: 鏈€澶у綍闊虫椂闀匡紙榛樿 10000ms锛?        # command_silence_ms: 闈欓煶鍋滄鏃堕暱锛堥粯璁?1500ms锛?
    def start(self, max_duration=None, silence_duration=None) -> bool:
        """寮€濮嬪綍闊?        - max_duration 榛樿浠?config 璇诲彇
        - silence_duration 榛樿浠?config 璇诲彇
        - VAD 鑷姩妫€娴嬭闊冲紑濮嬪拰缁撴潫
        """
        # 鍒濆鍖?webrtcvad.Vad(aggressiveness)
        # 鍚姩 sd.InputStream(int16, blocksize=frame_size)
        # 鍚姩 _process_loop 瀹堟姢绾跨▼
```

**褰曢煶娴佺▼**锛?
```
鍞ら啋瑙﹀彂 鈫?CommandRecorder.start()
     鈹?     鈻?鎸佺画褰曢煶锛堢疮绉墍鏈夊抚锛屾棤璁烘槸鍚﹁闊筹級
     鈹?     鈹溾攢鈹€ VAD 妫€娴嬪埌璇煶 鈫?鏍囪 speech 寮€濮?     鈹?     鈹溾攢鈹€ VAD 妫€娴嬪埌闈欓煶 鈫?绱Н silence
     鈹?     鈹溾攢鈹€ silence > command_silence_ms 鈫?鍋滄褰曢煶
     鈹?     鈹斺攢鈹€ 鎬绘椂闀?> command_max_ms 鈫?寮哄埗鍋滄
          鈹?          鈻?     鎷兼帴 buffer 鈫?int16 鈫?float32 (/ 32768.0)
          鈹?          鈻?     on_complete(audio_float32, duration_sec)
          鈹?          鈻?     涓婁紶鍒版湇鍔″櫒 STT 鈫?鏂囨湰 鈫?LLM 鈫?鍥炲
```

### 16.8 鍗曚緥妯″紡

```python
# wake_detector.py
_wake_detector = None
_wake_lock = threading.Lock()

def get_wake_detector() -> WakeWordDetector:
    global _wake_detector
    if _wake_detector is None:
        with _wake_lock:
            if _wake_detector is None:
                _wake_detector = WakeWordDetector()
    return _wake_detector

# command_recorder.py
_command_recorder = None
_recorder_lock = threading.Lock()

def get_command_recorder() -> CommandRecorder:
    global _command_recorder
    if _command_recorder is None:
        with _recorder_lock:
            if _command_recorder is None:
                _command_recorder = CommandRecorder()
    return _command_recorder
```

鍙岄噸妫€鏌ラ攣纭繚绾跨▼瀹夊叏鐨勫崟渚嬪垱寤恒€?
---

## 17. STT 璇煶璇嗗埆

### 17.1 妯″潡姒傝

**鐩綍**锛歚legacy/backend/stt/`

| 鏂囦欢 | 琛屾暟 | 鐢ㄩ€?|
|------|------|------|
| `__init__.py` | 1 | 鍖呮枃妗ｅ瓧绗︿覆 |
| `whisper_engine.py` | 119 | faster-whisper 寮曟搸灏佽 |

### 17.2 WhisperSTT

**鏂囦欢**锛歚legacy/backend/stt/whisper_engine.py`锛?19 琛岋級

```python
class WhisperSTT:
    """faster-whisper 璇煶璇嗗埆寮曟搸"""

    def __init__(self):
        # HF 闀滃儚棰勮缃紙瀵煎叆鍓嶈缃紝鍥藉唴鍙嬪ソ锛?        os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
        os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

        cfg = config.whisper
        self.model_size = cfg.model_size    # e.g. "base"
        self.device = cfg.device            # "cpu"
        self.compute_type = cfg.compute_type # "int8"
        self.language = cfg.language        # "zh"
        self._model = None

    def _load_model(self):
        """鍔犺浇妯″瀷锛堜紭鍏堟湰鍦帮紝鍥為€€鍦ㄧ嚎锛?""
        backend_dir = Path(__file__).resolve().parent.parent
        local_path = backend_dir / "data" / config.whisper.local_model_dir

        # 浼樺厛绾?1锛氭湰鍦拌矾寰?        if local_path.exists():
            # 妫€鏌ユ槸鍚﹀寘鍚?model.bin 鎴?model.safetensors
            model_files = list(local_path.glob("model.*"))
            if model_files:
                self._model = WhisperModel(
                    str(local_path), device=self.device,
                    compute_type=self.compute_type
                )
                return

        # 浼樺厛绾?2锛氬湪绾夸笅杞斤紙浣跨敤 hf-mirror 闀滃儚锛?        self._model = WhisperModel(
            self.model_size, device=self.device,
            compute_type=self.compute_type
        )
```

### 17.3 鍏抽敭閰嶇疆

鏉ヨ嚜 `config.whisper`锛?
| 鍙傛暟 | 榛樿鍊?| 璇存槑 |
|------|--------|------|
| `model_size` | "base" | 妯″瀷灏哄锛坱iny/base/small/medium/large锛?|
| `device` | "cpu" | 鎺ㄧ悊璁惧锛圕PU锛岄伩鍏嶄笌 LM Studio 浜夌敤 GPU锛?|
| `compute_type` | "int8" | 璁＄畻绮惧害锛坕nt8 閲忓寲锛孋PU 鍙嬪ソ锛?|
| `language` | "zh" | 璇嗗埆璇█ |
| `local_model_dir` | "whisper_model" | 鏈湴妯″瀷鐩綍锛堢浉瀵?`backend/data/`锛?|

### 17.4 杞綍鏂规硶

```python
def transcribe(self, audio_data: np.ndarray, sample_rate: int = 16000) -> str:
    """璇嗗埆闊抽鏁版嵁"""
    # dtype 杞崲
    if audio_data.dtype != np.float32:
        audio_data = audio_data.astype(np.float32)
    # 褰掍竴鍖?    if np.max(np.abs(audio_data)) > 1.0:
        audio_data = audio_data / np.max(np.abs(audio_data))
    # 澶氬０閬?鈫?鍗曞０閬?    if len(audio_data.shape) > 1:
        audio_data = np.mean(audio_data, axis=1)

    # 杞綍锛坆eam_size=5, vad_filter=True锛?    segments, _ = self._model.transcribe(
        audio_data, language=self.language,
        beam_size=5, vad_filter=True
    )
    return "".join(seg.text for seg in segments)

def transcribe_file(self, audio_path: str) -> str:
    """璇嗗埆闊抽鏂囦欢"""
    segments, _ = self._model.transcribe(
        audio_path, language=self.language,
        beam_size=5, vad_filter=True
    )
    return "".join(seg.text for seg in segments)
```

**VAD 杩囨护宸紓**锛?
- `WhisperSTT.transcribe()`锛歚vad_filter=True`锛堣嚜鍔ㄨ烦杩囬潤闊虫锛?- `WakeWordDetector._finalize_speech_segment()`锛歚vad_filter=False`锛堝凡鐢?WebRTC VAD 鍒囧垎锛屾棤闇€ Whisper 鍐呯疆 VAD锛?
### 17.5 鍗曚緥宸ュ巶

```python
_stt_instance = None

def get_stt() -> WhisperSTT:
    global _stt_instance
    if _stt_instance is None:
        _stt_instance = WhisperSTT()
    return _stt_instance
```

鍞ら啋璇嶆娴嬪櫒澶嶇敤姝ゅ叏灞€瀹炰緥锛坄_load_whisper_async` 涓皟鐢?`get_stt()`锛夛紝閬垮厤鍔犺浇涓や唤妯″瀷銆?
---

## 18. TTS 璇煶鍚堟垚

### 18.1 妯″潡姒傝

**鐩綍**锛歚legacy/backend/tts/`

| 鏂囦欢 | 琛屾暟 | 鐢ㄩ€?|
|------|------|------|
| `__init__.py` | 1 | 鍖呮枃妗ｅ瓧绗︿覆 |
| `chattts_engine.py` | 96 | ChatTTS 寮曟搸灏佽 |

### 18.2 ChatTTSEngine

**鏂囦欢**锛歚legacy/backend/tts/chattts_engine.py`锛?6 琛岋級

```python
class ChatTTSEngine:
    """ChatTTS 璇煶鍚堟垚寮曟搸锛堝浐瀹氶煶鑹?seed=42锛?""

    SAMPLE_RATE = 24000  # ChatTTS 鍥哄畾杈撳嚭 24kHz

    def __init__(self):
        cfg = config.chattts
        self.device = cfg.device           # "cpu"
        self.speaker_seed = cfg.speaker_seed # 42
        self.speed = cfg.speed             # 1.0
        self.temperature = cfg.temperature  # 0.3

        self.chat = ChatTTS.Chat()
        self.chat.load(compile=False)  # 鍏抽棴 compile锛岄伩鍏?torch 缂栬瘧寮€閿€

        # 鍥哄畾闊宠壊
        torch.manual_seed(self.speaker_seed)
        self.speaker_embedding = self.chat.sample_random_speaker()
```

### 18.3 鍏抽敭閰嶇疆

鏉ヨ嚜 `config.chattts`锛?
| 鍙傛暟 | 榛樿鍊?| 璇存槑 |
|------|--------|------|
| `device` | "cpu" | 鎺ㄧ悊璁惧锛圕PU锛岄伩鍏嶄笌 LM Studio 浜夌敤 GPU锛?|
| `speaker_seed` | 42 | 闊宠壊绉嶅瓙锛堝悓涓€ seed 澶嶇幇鍚屼竴闊宠壊锛?|
| `speed` | 1.0 | 璇€熷€嶇巼 |
| `temperature` | 0.3 | 閲囨牱娓╁害 |

### 18.4 鍚堟垚鍙傛暟

```python
def synthesize(self, text: str) -> tuple[np.ndarray, int]:
    """鍚堟垚璇煶"""
    if not text.strip():
        raise ValueError("鏂囨湰涓嶈兘涓虹┖")

    wavs = self.chat.infer(
        [text],
        use_decoder=True,
        do_text_normalization=True,
        params_infer_code=ChatTTS.Chat.InferCodeParams(
            spk_emb=self.speaker_embedding,  # 闊宠壊
            temperature=self.temperature,     # 0.3
            top_P=0.7,
            top_K=20,
        ),
        params_refine_text=ChatTTS.Chat.InferRefineParams(
            temperature=0.7,
            top_P=0.7,
            top_K=20,
            oral=2,    # 鍙ｈ鍖栫▼搴︼紙0-9锛?            laugh=1,   # 绗戝０鍊惧悜锛?-9锛?            breath=1,  # 鍛煎惛澹板€惧悜锛?-9锛?        ),
        stream=False,  # 闈炴祦寮忓悎鎴?    )

    audio = wavs[0].numpy().astype(np.float32)
    # 宄板€煎綊涓€鍖?    audio = audio / max(abs(audio))
    return audio, self.SAMPLE_RATE  # (audio, 24000)
```

### 18.5 鍚堟垚娴佺▼

```
鏂囨湰杈撳叆
  鈹?  鈻?ChatTTS.infer([text], ...)
  鈹?  鈹溾攢鈹€ InferCodeParams: spk_emb(鍥哄畾闊宠壊), temperature=0.3, top_P=0.7, top_K=20
  鈹?  鈹溾攢鈹€ InferRefineParams: oral=2, laugh=1, breath=1锛堝彛璇寲璋冮煶锛?  鈹?  鈻?Tensor 鈫?numpy 鈫?float32
  鈹?  鈻?宄板€煎綊涓€鍖? audio / max(abs(audio))
  鈹?  鈻?杩斿洖 (audio, 24000) 鈫?AudioPlayer.play()
```

### 18.6 鏂囦欢淇濆瓨

```python
def save(self, text: str, output_path: str) -> str:
    """鍚堟垚骞朵繚瀛樹负 wav 鏂囦欢"""
    audio, sr = self.synthesize(text)
    tensor = torch.from_numpy(audio).unsqueeze(0)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    torchaudio.save(output_path, tensor, sr)
    return output_path
```

### 18.7 鍗曚緥宸ュ巶

```python
_tts_instance = None

def get_tts() -> ChatTTSEngine:
    global _tts_instance
    if _tts_instance is None:
        _tts_instance = ChatTTSEngine()
    return _tts_instance
```

---

## 19. 瀹夊叏涓庡閿欐鏋?
### 19.1 妯″潡姒傝

**鐩綍**锛歚legacy/backend/safety/`

| 鏂囦欢 | 琛屾暟 | 鐢ㄩ€?|
|------|------|------|
| `__init__.py` | 31 | 缁熶竴瀵煎嚭 |
| `exceptions.py` | 46 | 鑷畾涔夊紓甯稿眰绾?|
| `logger.py` | 138 | 涓夌骇鏃ュ織杞浆 |
| `atomic.py` | 150 | 鍘熷瓙 IO 鎿嶄綔 |
| `circuit_breaker.py` | 163 | 鏂矾鍣ㄦā寮?|
| `degradation.py` | 155 | 4 绾ч檷绾х鐞?|
| `retry.py` | 143 | 鎸囨暟閫€閬块噸璇?|

### 19.2 寮傚父灞傜骇

**鏂囦欢**锛歚legacy/backend/safety/exceptions.py`锛?6 琛岋級

```
SafetyError (鍩虹被)
鈹溾攢鈹€ message: str
鈹溾攢鈹€ component: str
鈹溾攢鈹€ recoverable: bool
鈹?鈹溾攢鈹€ DegradedError          (recoverable=False)
鈹?  鈹斺攢鈹€ degraded_to: str
鈹?鈹溾攢鈹€ CircuitOpenError       (recoverable=True)
鈹?  鈹斺攢鈹€ reset_after: float = 60.0
鈹?鈹溾攢鈹€ AtomicWriteError       (recoverable=False)
鈹?  鈹斺攢鈹€ path: str
鈹?  鈹斺攢鈹€ cause: Exception
鈹?鈹斺攢鈹€ RetryExhaustedError    (recoverable=True)
    鈹斺攢鈹€ attempts: int
    鈹斺攢鈹€ last_error: Exception
```

### 19.3 鏃ュ織绯荤粺

**鏂囦欢**锛歚legacy/backend/safety/logger.py`锛?38 琛岋級

**涓夌骇鏂囦欢杞浆**锛?
| 鏂囦欢 | 鏈€澶уぇ灏?| 澶囦唤鏁?| 绾у埆 | Handler |
|------|---------|--------|------|---------|
| `pet_ai.log` | 5 MB | 5 浠?| ALL | `RotatingFileHandler` |
| `pet_ai_error.log` | 5 MB | 5 浠?| ERROR+ | `RotatingFileHandler` |
| `pet_ai_crash.log` | 2 MB | 3 浠?| CRITICAL | `RotatingFileHandler` |

**鏃ュ織鐩綍**锛歚backend/data/logs/`

**鏍煎紡**锛歚%(asctime)s [%(levelname)-7s] [%(name)-20s] %(message)s`
**鏃ユ湡鏍煎紡**锛歚%Y-%m-%d %H:%M:%S`

**鎺у埗鍙拌緭鍑?*锛歚StreamHandler(sys.stderr)`锛堢敤 stderr 閬垮厤姹℃煋 stdout JSON 杈撳嚭锛?
**绗笁鏂瑰簱闄嶅櫔**锛?
| 搴?| 绾у埆 |
|----|------|
| `urllib3` | WARNING |
| `httpx` | WARNING |
| `httpcore` | WARNING |
| `openai` | WARNING |
| `chromadb` | WARNING |

**鍒濆鍖栦繚鎶?*锛氬弻閲嶆鏌ラ攣锛屽叏灞€浠呭垵濮嬪寲涓€娆°€?
```python
def setup_logging(level="INFO"):
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if _initialized:
            return
        # ... 鍒濆鍖?handlers ...
        _initialized = True
```

**鏌ヨ鎺ュ彛**锛?
- `get_recent_logs(lines=100, level="all")` 鈥?璇诲彇鏈€杩?N 琛屾棩蹇?- `get_error_logs(lines=50)` 鈥?璇诲彇閿欒鏃ュ織

### 19.4 鍘熷瓙 IO

**鏂囦欢**锛歚legacy/backend/safety/atomic.py`锛?50 琛岋級

**鏍稿績娴佺▼**锛堜互 `atomic_write` 涓轰緥锛夛細

```
1. 鑾峰彇璺緞閿?_get_lock(path)
   鈹斺攢鈹€ 鎸夎矾寰勫姞閿侊紝閬垮厤骞跺彂鍐欏啿绐?       _path_locks: Dict[str, Lock] + _path_locks_guard

2. os.makedirs(dir, exist_ok=True) 纭繚鐩綍

3. tempfile.mkstemp(dir=鍚岀洰褰? suffix=".tmp.__atomic__", prefix=basename+"..")
   鈹斺攢鈹€ 鍚岀洰褰曚繚璇佸悓涓€鏂囦欢绯荤粺锛屽彲鍘熷瓙鏇挎崲

4. os.fdopen(tmp_fd, "w", newline="") 鍐欏叆
   鈹斺攢鈹€ f.write(content)
   鈹斺攢鈹€ f.flush()
   鈹斺攢鈹€ os.fsync(f.fileno())  鈫?寮哄埗钀界洏

5. os.replace(tmp_path, path)
   鈹斺攢鈹€ Windows/Unix 鍧囧師瀛愮殑鏇挎崲

6. 澶辫触鏃舵竻鐞嗭細鍏抽棴 fd銆佸垹闄や复鏃舵枃浠躲€佹姏 AtomicWriteError
```

**JSON 瀹夊叏璇?*锛?
```python
def atomic_read_json(path, default=None):
    """瀹夊叏璇?JSON锛屾枃浠舵崯鍧忚繑鍥?default"""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (JSONDecodeError, UnicodeDecodeError, OSError) as e:
        logger.warning(f"JSON 璇诲彇澶辫触锛岃繑鍥為粯璁ゅ€? {path}: {e}")
        return default
```

**鍏抽敭甯搁噺**锛?
- `_TMP_SUFFIX = ".tmp.__atomic__"`
- `_path_locks: Dict[str, threading.Lock]`锛堟寜璺緞閿侊級

### 19.5 鏂矾鍣?
**鏂囦欢**锛歚legacy/backend/safety/circuit_breaker.py`锛?63 琛岋級

**涓夋€佺姸鎬佹満**锛?
```
        杩炵画澶辫触 >= failure_threshold (5)
   鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?   鈹?                             鈻?鈹屸攢鈹€鈹粹攢鈹€鈹?                     鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹?鈹侰LOSED鈹傗梽鈹€鈹€鈹€鈹€ 鎴愬姛 鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?OPEN 鈹?鈹斺攢鈹€鈹攢鈹€鈹?                     鈹斺攢鈹€鈹攢鈹€鈹€鈹?   鈹?                             鈹?   鈹?                 reset_timeout (60s) 鍚?   鈹?                 涓嬫璁块棶鑷姩杞?   鈹?                             鈹?   鈹?                             鈻?   鈹?                        鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?   鈹?           鎴愬姛          鈹侶ALF_OPEN 鈹?   鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?(璇曟帰)   鈹?                             鈹斺攢鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹?                                  鈹?澶辫触
                                  鈻?                              鍥炲埌 OPEN
```

**鏋勯€犲弬鏁?*锛?
| 鍙傛暟 | 榛樿鍊?| 璇存槑 |
|------|--------|------|
| `name` | 鈥?| 鏂矾鍣ㄥ悕绉?|
| `failure_threshold` | 5 | 杩炵画澶辫触闃堝€?|
| `reset_timeout` | 60.0 | 鐔旀柇鍚庢仮澶嶇鏁?|
| `half_open_max_calls` | 1 | 鍗婂紑鐘舵€佹渶澶ц瘯鎺㈣皟鐢ㄦ暟 |

**鍏ㄥ眬娉ㄥ唽琛?*锛?
```python
_breakers = {}           # name 鈫?CircuitBreaker
_breakers_lock = threading.Lock()

def get_breaker(name, **kwargs) -> CircuitBreaker:
    """鑾峰彇鎴栧垱寤烘柇璺櫒锛堝叏灞€娉ㄥ唽琛級"""

def circuit_call(name, func, *args, failure_threshold=5,
                 reset_timeout=60.0, **kwargs):
    """渚挎嵎璋冪敤锛氬寘瑁规柇璺櫒鎵ц鍑芥暟"""

def get_all_breaker_stats() -> list:
    """鑾峰彇鎵€鏈夋柇璺櫒鐘舵€佸揩鐓?""
```

### 19.6 闄嶇骇绠＄悊

**鏂囦欢**锛歚legacy/backend/safety/degradation.py`锛?55 琛岋級

**4 绾ч檷绾?*锛?
| 绾у埆 | 甯搁噺 | 璇存槑 | 绀轰緥 |
|------|------|------|------|
| 姝ｅ父 | `NORMAL = "normal"` | 鍏ㄥ姛鑳借繍琛?| 杩滅▼鏈嶅姟鍣ㄥ彲鐢?|
| 闄嶇骇 | `DEGRADED = "degraded"` | 閮ㄥ垎鍔熻兘闄嶇骇 | 杩滅▼涓嶅彲鐢紝鍥為€€鏈湴 LLM |
| 涓ラ噸 | `CRITICAL = "critical"` | 鏍稿績鍔熻兘鍙楅檺 | 鏈湴 LLM 涔熶笉鍙敤 |
| 绂荤嚎 | `OFFLINE = "offline"` | 涓嶅彲鐢?| 鎵€鏈夊悗绔笉鍙敤 |

**DegradationEvent 瀛楁**锛?
```python
@dataclass
class DegradationEvent:
    component: str          # 缁勪欢鍚?    level: DegradationLevel # 闄嶇骇绾у埆
    message: str            # 鎻忚堪
    fallback: str           # 闄嶇骇鏂规
    timestamp: float = time.time()
    user_notified: bool = False
    recovered: bool = False
```

**DegradationManager**锛?
```python
class DegradationManager:
    _max_history = 100
    _events: Dict[str, DegradationEvent]  # component 鈫?鏈€鏂颁簨浠?    _history: List[DegradationEvent]      # 鍘嗗彶璁板綍
    _notify_callbacks: List[Callable]     # 閫氱煡鍥炶皟

    def report_degradation(self, component, level, message, fallback,
                           notify_user=True):
        """鎶ュ憡闄嶇骇锛岃Е鍙戝洖璋?""

    def report_recovery(self, component):
        """鎶ュ憡鎭㈠锛岃Е鍙戝洖璋冿紙甯?recovered=True锛?""

    def register_notify_callback(self, callback):
        """娉ㄥ唽鍥炶皟锛堝墠绔彲娉ㄥ唽 SSE 鎺ㄩ€侊級"""
```

### 19.7 閲嶈瘯鏈哄埗

**鏂囦欢**锛歚legacy/backend/safety/retry.py`锛?43 琛岋級

**瑁呴グ鍣ㄧ敤娉?*锛?
```python
@retry(max_attempts=3, delay=1.0, backoff=2.0,
       max_delay=30.0, exceptions=(ConnectionError, TimeoutError))
def call_remote_api():
    ...
```

**鍙傛暟璇存槑**锛?
| 鍙傛暟 | 榛樿鍊?| 璇存槑 |
|------|--------|------|
| `max_attempts` | 3 | 鏈€澶у皾璇曟鏁帮紙鍚娆★級 |
| `delay` | 1.0 | 鍒濆寤惰繜锛堢锛?|
| `backoff` | 2.0 | 閫€閬垮€嶆暟锛堟寚鏁伴€€閬匡級 |
| `max_delay` | 30.0 | 寤惰繜涓婇檺锛堢锛?|
| `exceptions` | (Exception,) | 瑙﹀彂閲嶈瘯鐨勫紓甯哥被鍨?|
| `on_retry` | None | 鍥炶皟 `(exception, attempt, max_attempts)` |

**閫€閬垮簭鍒楃ず渚?*锛坉elay=1.0, backoff=2.0锛夛細

```
灏濊瘯 1: 绔嬪嵆鎵ц
澶辫触 鈫?绛夊緟 1.0s
灏濊瘯 2: 鎵ц
澶辫触 鈫?绛夊緟 2.0s
灏濊瘯 3: 鎵ц
澶辫触 鈫?鎶涘嚭 RetryExhaustedError
```

### 19.8 瀹夊叏 API 绔偣

瀹㈡埛绔悗绔彁渚涘畨鍏ㄧ浉鍏?API锛?
| 绔偣 | 鏂规硶 | 鍔熻兘 |
|------|------|------|
| `/safety/status` | GET | 闄嶇骇鐘舵€?+ 鏂矾鍣ㄧ姸鎬?+ 閿欒鏃ュ織 |
| `/safety/logs` | GET | 鏈€杩戞棩蹇?|
| `/safety/reset` | POST | 閲嶇疆闄嶇骇鍜屾柇璺櫒 |

---

## 20. 瀛樺偍绯荤粺

### 20.1 妯″潡姒傝

**鐩綍**锛歚legacy/backend/storage/`

| 鏂囦欢 | 琛屾暟 | 鐢ㄩ€?|
|------|------|------|
| `__init__.py` | 0 | 绌烘枃浠?|
| `history_storage.py` | 90 | 瀵硅瘽鍘嗗彶鎸佷箙鍖?|

### 20.2 HistoryStorage

**鏂囦欢**锛歚legacy/backend/storage/history_storage.py`锛?0 琛岋級

**瀛樺偍鏂囦欢**锛? 涓?JSON 鏂囦欢锛屽叏閮ㄤ娇鐢ㄥ師瀛愬啓鍏ワ級锛?
| 鏂囦欢 | 璺緞 | 鍐呭 |
|------|------|------|
| `chat_history.json` | `backend/data/chat_history.json` | 瀹屾暣瀵硅瘽鍘嗗彶 |
| `chat_history_display.json` | 鍚岀洰褰?| 鍓嶇灞曠ず鍘嗗彶锛堝惈瀵屾枃鏈級 |
| `chat_history_token_usage.json` | 鍚岀洰褰?| 鐪熷疄 token 鐢ㄩ噺缁熻 |

**鍏抽敭鏂规硶**锛?
```python
class HistoryStorage:
    def __init__(self):
        self.storage_path = Path(__file__).parent.parent / "data" / "chat_history.json"
        self.display_path = self.storage_path.with_stem(
            self.storage_path.stem + "_display"
        )
        self.token_usage_path = self.storage_path.with_stem(
            self.storage_path.stem + "_token_usage"
        )
        # 鑷姩鍒涘缓鐩綍
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)

    def save_history(self, history: List[Dict[str, str]]):
        """淇濆瓨瀹屾暣鍘嗗彶锛堝師瀛愬啓鍏ワ級"""
        atomic_write_json(self.storage_path, {"history": history})

    def load_history(self) -> List[Dict[str, str]]:
        """鍔犺浇鍘嗗彶锛堟枃浠舵崯鍧忚繑鍥炵┖鍒楄〃锛?""
        data = atomic_read_json(self.storage_path, default={"history": []})
        return data.get("history", [])

    def save_token_usage(self, prompt_tokens, completion_tokens, total_tokens):
        """淇濆瓨 token 鐢ㄩ噺锛堣法閲嶅惎鎸佷箙鍖栵級"""
        atomic_write_json(self.token_usage_path, {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "updated_at": _now_ts()
        })

    def clear_history(self):
        """娓呯┖鍘嗗彶锛堝垹闄?3 涓枃浠讹級"""
        for path in [self.storage_path, self.display_path, self.token_usage_path]:
            try:
                path.unlink()
            except FileNotFoundError:
                pass
            except Exception as e:
                logger.warning(f"鍒犻櫎澶辫触 {path}: {e}")

# 鍏ㄥ眬鍗曚緥
history_storage = HistoryStorage()
```

### 20.3 鍘嗗彶璁板綍鏍煎紡

```json
{
  "history": [
    {
      "role": "user",
      "content": "浣犲ソ",
      "timestamp": "2026-07-30 10:47:42",
      "images": []
    },
    {
      "role": "assistant",
      "content": "[2026-07-30 10:48:15] 涓讳汉濂藉憖~",
      "timestamp": "2026-07-30 10:49:34"
    }
  ]
}
```

**瀛楁璇存槑**锛?
- `role`锛歚user` 鎴?`assistant`
- `content`锛氭秷鎭枃鏈紙assistant 娑堟伅鍓嶅彲鑳藉甫鏃堕棿鎴冲墠缂€锛?- `timestamp`锛氬鎴风鏈湴鏃堕棿 `YYYY-MM-DD HH:MM:SS`
- `images`锛氬浘鐗囧垪琛紙浠?user 娑堟伅锛屾瘡椤瑰惈 `mime` 鍜?`base64`锛?
### 20.4 鍘熷瓙鍐欏叆淇濊瘉

鎵€鏈夊啓鍏ユ搷浣滈€氳繃 `safety.atomic_write_json` 瀹屾垚锛?
1. 涓存椂鏂囦欢鍐欏叆锛堝悓鐩綍锛宍.tmp.__atomic__` 鍚庣紑锛?2. `fsync` 寮哄埗钀界洏
3. `os.replace` 鍘熷瓙鏇挎崲
4. 璺緞閿侀伩鍏嶅苟鍙戝啿绐?5. 澶辫触鎶?`AtomicWriteError`

**璇诲彇淇濊瘉**锛?
- JSON 瑙ｆ瀽澶辫触杩斿洖 `default` 鍊?- 鏂囦欢涓嶅瓨鍦ㄨ繑鍥?`default` 鍊?- Unicode 瑙ｇ爜澶辫触杩斿洖 `default` 鍊?- 涓嶆姏寮傚父锛屼繚璇佽皟鐢ㄦ柟瀹夊叏

### 20.5 token 鐢ㄩ噺鎸佷箙鍖?
```json
{
  "prompt_tokens": 15234,
  "completion_tokens": 8921,
  "total_tokens": 24155,
  "updated_at": "2026-07-30 10:49:34"
}
```

**娓呯┖鍘嗗彶琛屼负**锛堥噸瑕佺害鏉燂級锛?
娓呯┖鐭湡璁板繂鎴栧叏閮ㄨ蹇嗘椂锛屽繀椤诲悓鏃讹細
1. 娓呯┖鍐呭瓨涓殑 `conversation_history`
2. 鍒犻櫎 `chat_history.json`
3. 鍒犻櫎 `chat_history_display.json`
4. 鍒犻櫎 `chat_history_token_usage.json`
5. 娓呴櫎瀹氭椂浠诲姟鎻愰啋锛坄.task-reminder` 鍏冪礌锛?
---

## 21. 鐩戞帶涓庣粺璁＄郴缁?
### 21.1 妯″潡姒傝

**鐩綍**锛歚legacy/backend/monitoring/`

| 鏂囦欢 | 琛屾暟 | 鐢ㄩ€?|
|------|------|------|
| `__init__.py` | 1 | 鍖呮枃妗ｅ瓧绗︿覆 |
| `system_monitor.py` | 562 | 绯荤粺璧勬簮鐩戞帶 |
| `task_tracker.py` | 145 | 浠诲姟杩借釜鍣?|

### 21.2 SystemMonitor

**鏂囦欢**锛歚legacy/backend/monitoring/system_monitor.py`锛?62 琛岋級

**鏍稿績璁捐**锛氬悗鍙?1Hz 缁熶竴閲囨牱绾跨▼ + 璇锋眰鏃跺彧璇荤紦瀛?
```
鍚庡彴閲囨牱绾跨▼锛堟瘡 1 绉掞級           HTTP 璇锋眰
鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€           鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€
  鈹?                               鈹?  鈹溾攢鈹€ 绯荤粺 CPU%                    鈹?  鈹溾攢鈹€ 鍚庣杩涚▼ CPU%                鈹?  鈹溾攢鈹€ 鍓嶇杩涚▼ CPU%                鈹?  鈹溾攢鈹€ 纾佺洏 IO 閫熷害                 鈹?  鈹溾攢鈹€ 缃戠粶閫熷害                     鈹?  鈹?                               鈹?  鈻?缂撳瓨鍒版ā鍧楃骇鍙橀噺               鈹?                          鈼勨攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?                          璇诲彇缂撳瓨锛堜笉闃诲锛?                          + 鍗虫椂閲囬泦 GPU/鍐呭瓨
```

**渚濊禆妫€鏌ワ紙浼橀泤闄嶇骇锛?*锛?
```python
PSUTIL_AVAILABLE = False
PYNVML_AVAILABLE = False

try:
    import psutil
    psutil.cpu_percent(interval=0.0)  # 鍒濆鍖栧熀绾?    PSUTIL_AVAILABLE = True
except ImportError:
    pass

try:
    import pynvml
    PYNVML_AVAILABLE = True
except ImportError:
    pass
```

**鍏抽敭甯搁噺**锛?
| 甯搁噺 | 鍊?| 璇存槑 |
|------|-----|------|
| `_HISTORY_MAX` | 60 | 鍘嗗彶缂撳啿闀垮害锛?0 鐐硅秼鍔匡級 |
| `_history_buffer` | `deque(maxlen=60)` | 鐜舰缂撳啿 |
| 閲囨牱闂撮殧 | 1 绉?| 鍚庡彴绾跨▼棰戠巼 |

**鍓嶇杩涚▼璇嗗埆**锛堟寜 name 鍒嗙被锛夛細

| 杩涚▼鍚?| 鍒嗙被 |
|--------|------|
| `desktoppetlauncher` | `launcher` |
| `desktoppet` | `ue5` |
| `electron` | `electron` |
| `node` / `node.exe` | `node` |

**GPU 閲囬泦**锛堝璁惧閬嶅巻锛夛細

姣忓紶 GPU 杩斿洖锛?
```python
{
    "index": 0,
    "name": "NVIDIA GeForce RTX 4060 Laptop GPU",
    "gpu_percent": 45.2,        # GPU 鍒╃敤鐜?    "memory_total_mb": 8192.0,
    "memory_used_mb": 3456.7,
    "memory_percent": 42.2,
    "temperature": 72,           # 娓╁害锛堚剝锛?    "fan_speed": 65,             # 椋庢墖杞€燂紙%锛?    "power_usage_w": 45.3,       # 鍔熻€楋紙W锛?    "power_limit_w": 170.0       # 鍔熻€椾笂闄愶紙W锛?}
```

**pet_total CPU 璁＄畻**锛?
```python
# 鍗曟牳 100% 鍩哄噯锛屽杩涚▼鐩稿姞鍐嶉櫎浠ユ牳鏁?pet_total_cpu = sum(cpu_percent for all pet processes) / cpu_count
```

### 21.3 TaskTracker

**鏂囦欢**锛歚legacy/backend/monitoring/task_tracker.py`锛?45 琛岋級

**绾跨▼瀹夊叏浠诲姟杩借釜鍣?*锛屾敮鎸佷笂涓嬫枃绠＄悊鍣細

```python
class TaskTracker:
    def __init__(self):
        self._max_active = 200
        self._max_history = 100    # deque(maxlen=100)
        self._max_errors = 50      # deque(maxlen=50)
        self._active: Dict[str, dict] = {}
        self._history = deque(maxlen=100)
        self._errors = deque(maxlen=50)
        self._lock = threading.RLock()
        self._counter = 0

    def start(self, task_type, description, meta=None) -> str:
        """寮€濮嬩换鍔★紝杩斿洖 task_id"""
        tid = f"task_{int(time.time())}_{self._counter}"
        self._counter += 1
        with self._lock:
            self._active[tid] = {
                "task_type": task_type,
                "description": description,
                "meta": meta or {},
                "start_time": time.time(),
                "status": "running"
            }
        return tid

    def finish(self, tid, success=True, result="", error=""):
        """瀹屾垚浠诲姟"""
        # result 鎴?500 瀛楃锛宔rror 鎴?1000 瀛楃
        ...
```

**涓婁笅鏂囩鐞嗗櫒鐢ㄦ硶**锛?
```python
with task_tracker.track("llm_call", "LLM 鎺ㄧ悊", meta={"model": "qwen3.6"}) as tid:
    result = call_llm(...)
    # 寮傚父鑷姩璁板綍鍒?errors
    # 姝ｅ父閫€鍑鸿嚜鍔?finish(success=True)
```

**浠诲姟 ID 鏍煎紡**锛歚task_{timestamp}_{counter}`锛屽 `task_1785380466_42`

### 21.4 token 閫熷害杩借釜

**鏂囦欢**锛歚legacy/backend/metrics/token_speed_tracker.py`锛?98 琛岋級

杩借釜 LLM 璋冪敤鐨?token 閫熷害鎸囨爣锛?
- 妯″瀷鍚嶇О
- 鎬昏皟鐢ㄦ鏁?- 骞冲潎鑰楁椂
- 鏈€杩戣€楁椂
- 閿欒娆℃暟
- 鏈€杩戣皟鐢ㄦ椂闂?- tokens/s
- 瀛楃/s锛堢敤浜庨潪 token 璁℃暟鐨勬ā鍨嬪 OpenClaw锛?
### 21.5 鐩戞帶 API 绔偣

| 绔偣 | 鏂规硶 | 鍔熻兘 |
|------|------|------|
| `/monitor/system` | GET | 绯荤粺璧勬簮鐘舵€?|
| `/monitor/tasks` | GET | 浠诲姟杩借釜鐘舵€?|
| `/monitor/metrics` | GET | token 閫熷害鎸囨爣 |

---

## 22. OpenClaw 妗ユ帴

### 22.1 妯″潡姒傝

**鏂囦欢**锛歚legacy/backend/openclaw_bridge.py`锛?02 琛岋級

OpenClaw 鏄熀浜?WebSocket 鐨勫娓犻亾缃戝叧锛孒TTP `/v1/chat/completions` 涓嶅伐浣滐紝**姝ｇ‘鏂瑰紡鏄€氳繃 CLI 瀛愯繘绋嬭皟鐢?*锛歚node openclaw.mjs agent --agent main --message "..." --json`

### 22.2 璺緞瑙ｆ瀽锛堣縼绉诲弸濂斤級

```python
_BACKEND_DIR = Path(__file__).resolve().parent          # legacy/backend/
_PROJECT_ROOT = _BACKEND_DIR.parent                      # legacy/
_OPENCLAW_REPO_DIR = _PROJECT_ROOT / "openclaw-main"     # legacy/openclaw-main/
_OPENCLAW_CLI = _OPENCLAW_REPO_DIR / "openclaw.mjs"      # CLI 鍏ュ彛
_OPENCLAW_STATE_DIR = _PROJECT_ROOT / ".openclaw" / "state"
_OPENCLAW_CONFIG_PATH = _OPENCLAW_STATE_DIR / "openclaw.json"
```

鎵€鏈夎矾寰勫熀浜?`__file__` 瑙ｆ瀽锛屾暣涓?`legacy/` 鐩綍鍙暣浣撹縼绉汇€?
### 22.3 OpenClawConfig

```python
@dataclass
class OpenClawConfig:
    base_url: str = "http://127.0.0.1:18789"  # Gateway HTTP锛堜粎 /health锛?    token: str = ""                            # Gateway 璁よ瘉 token
    model: str = "lmstudio/qwen3.6@iq4_xs"    # 浠呮樉绀虹敤
    timeout: int = 180                         # CLI 瓒呮椂绉掓暟
    enabled: bool = True
    agent_id: str = "main"
    cli_path: str = ""           # 鐢辫矾寰勫父閲忓～鍏?    state_dir: str = ""          # 鐢辫矾寰勫父閲忓～鍏?    config_path: str = ""        # 鐢辫矾寰勫父閲忓～鍏?    project_root: str = ""       # 鐢辫矾寰勫父閲忓～鍏?```

### 22.4 CLI 璋冪敤

```python
def _run_cli(self, args, timeout=None):
    """鎵ц openclaw CLI 鍛戒护"""
    cmd = ["node", self.config.cli_path] + args

    # 鐜鍙橀噺娉ㄥ叆
    env = self._build_env()
    # OPENCLAW_STATE_DIR, OPENCLAW_HOME, OPENCLAW_CONFIG_PATH
    # OPENCLAW_GATEWAY_TOKEN锛堣 CLI 鑷姩璁よ瘉锛?
    # Windows 闅愯棌鎺у埗鍙?    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startupinfo.wShowWindow = subprocess.SW_HIDE
    creationflags = subprocess.CREATE_NO_WINDOW

    result = subprocess.run(
        cmd, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
        cwd=_OPENCLAW_REPO_DIR,
        env=env, timeout=timeout,
        startupinfo=startupinfo,
        creationflags=creationflags
    )

    # 瑙ｆ瀽 JSON 杈撳嚭
    parsed = self._parse_json(result.stdout)
    return {
        "ok": result.returncode == 0,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "returncode": result.returncode,
        "elapsed_ms": elapsed,
        "parsed": parsed
    }
```

### 22.5 鑱婂ぉ鏂规硶

```python
def chat(self, message, session_id=None, system_prompt=None, attachments=None):
    """鍚?OpenClaw agent 鍙戦€佹秷鎭?""
    args = ["agent", "--agent", self.config.agent_id,
            "--message", message, "--json",
            "--timeout", str(self.config.timeout)]
    if session_id:
        args.extend(["--session-id", session_id])

    # 棰濆 30s 缂撳啿
    result = self._run_cli(args, timeout=self.config.timeout + 30)

    if result["parsed"]:
        meta = result["parsed"].get("meta", {})
        # 鏂囨湰鎻愬彇浼樺厛绾?        content = (meta.get("finalAssistantVisibleText")
                   or meta.get("finalAssistantRawText")
                   or result["parsed"].get("payloads", [{}])[0].get("text", "")
                   or result["parsed"].get("summary", ""))
        session_id = meta.get("agentMeta", {}).get("sessionId")

    # token 閫熷害璁板綍
    try:
        metrics.get_token_speed_tracker().record_call_by_chars(
            model=f"openclaw/{self.config.model}",
            text_length=len(content),
            elapsed_sec=elapsed,
            chars_per_token=1.8
        )
    except Exception:
        pass  # 寮傚父鍚炴帀锛屼笉褰卞搷涓绘祦绋?
    return ChatResult(ok=True, content=content, ...)
```

### 22.6 浠诲姟缁撴灉娉ㄥ叆

```python
def inject_result(self, task_id, result, success=True,
                  session_id=None, reply_to=None):
    """娉ㄥ叆浠诲姟缁撴灉閫氱煡"""
    message = f"[妗岄潰瀹犵墿浠诲姟缁撴灉閫氱煡] task_id={task_id} 鐘舵€?{'鎴愬姛' if success else '澶辫触'}\n{result}\n璇峰熀浜庝互涓婄粨鏋滐紝閫氳繃鍘熷娑堟伅娓犻亾鍛婄煡鐢ㄦ埛浠诲姟瀹屾垚鎯呭喌銆?
    if reply_to:
        message += f"\n鍥炲鐩爣锛歿reply_to}"
    return self.chat(message, session_id)
```

### 22.7 璇婃柇鎺ュ彛

```python
def test_connection(self):
    """璇婃柇杩炴帴鐘舵€?""
    return {
        "enabled": self.config.enabled,
        "base_url": self.config.base_url,
        "model": self.config.model,
        "agent_id": self.config.agent_id,
        "cli_path": self.config.cli_path,
        "cli_exists": Path(self.config.cli_path).exists(),
        "state_dir": self.config.state_dir,
        "config_path": self.config.config_path,
        "config_exists": Path(self.config.config_path).exists(),
        "has_token": bool(self.config.token),
        "status": status  # disabled/unreachable/cli_missing/config_missing/ok
    }
```

### 22.8 OpenClaw 閰嶇疆瑕佹眰

- `api`: `"openai-completions"`
- `timeoutSeconds`: 1200
- `agentRuntime.id`: `"openclaw"`
- `gateway.remote.token`: 蹇呭～
- `codex` 鎻掍欢锛氱鐢?- `agents.defaults.thinkingDefault`: `"off"`锛坬wen3.6 thinking=medium 浼氬鑷?10+ 鍒嗛挓鎺ㄧ悊瓒呮椂锛?- `diagnostics.stuckSessionAbortMs`: 900000锛?5 鍒嗛挓锛岄伩鍏?OPENCLAW_DIRECT_ABORT锛?- `weixin` 鍜?`pet-bridge` 鎻掍欢锛氬繀椤诲惎鐢?- Gateway 绔彛锛?8789
- OpenClaw 鍜屾闈㈠疇鐗╁叡浜?qwen3.6@iq4_xs 妯″瀷锛?*浠呮敮鎸佷竴涓苟鍙戣姹?*

### 22.9 鍗曚緥宸ュ巶

```python
_bridge = None
_bridge_lock = threading.Lock()

def get_bridge(config=None) -> OpenClawBridge:
    global _bridge
    if _bridge is None:
        with _bridge_lock:
            if _bridge is None:
                _bridge = OpenClawBridge(config)
    return _bridge
```

---

## 23. 鏈嶅姟鍣ㄤ富鍏ュ彛

### 23.1 妯″潡姒傝

**鏂囦欢**锛歚server/backend/main.py`锛?55 琛岋級

鏈嶅姟鍣ㄤ富鍏ュ彛鍩轰簬 FastAPI 鏋勫缓锛屾寕杞?17 涓矾鐢辨ā鍧楋紝鎻愪緵 LLM 鎺ㄧ悊銆佽蹇嗙鐞嗐€佹悳绱€佷换鍔＄紪鎺掋€丱SINT 鎯呮姤銆佹枃妗ｈВ鏋愩€佸彲瑙嗗寲绛夊畬鏁村悗绔兘鍔涖€?
### 23.2 搴旂敤鍒濆鍖?
```python
app = FastAPI(
    title="Crowl Server",
    version="2.0.0",
    description="Crowl 妗岄潰瀹犵墿 AI 鏈嶅姟鍣ㄥ悗绔?
)

# 閮ㄧ讲鏈嶅姟鍣?DEPLOY_SERVER = "xx.xx.xx.xx"
```

### 23.3 涓棿浠舵寕杞介『搴?
```python
# 1. CORS锛堝厑璁告墍鏈夋潵婧愶級
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. API Key 鏍￠獙锛堝叏灞€锛?app.add_middleware(APIKeyMiddleware)

# 3. SENTINEL 鍚堣鎶ゆ爮锛堟潯浠舵寕杞斤級
if cfg.SENTINEL_ENABLED:
    app.add_middleware(EthicalGuardrailMiddleware, ...)
```

**涓棿浠舵墽琛岄『搴?*锛堣姹傛祦鍏ユ柟鍚戯級锛?
```
璇锋眰 鈫?CORS 鈫?APIKeyMiddleware 鈫?EthicalGuardrailMiddleware 鈫?璺敱澶勭悊鍣?```

### 23.4 璺敱鎸傝浇鎬昏

17 涓矾鐢辨ā鍧楀叏閮ㄤ娇鐢?`try/except` 瀹归敊鎸傝浇锛堝け璐ヤ粎璀﹀憡涓嶉樆濉炲惎鍔級锛?
| 璺敱妯″潡 | 鍓嶇紑 | 鏍囩 | 鏍稿績鍔熻兘 |
|---------|------|------|---------|
| `chat` | `/chat` | chat | 瀵硅瘽璺敱锛? 绔偣锛孲SE 娴佸紡锛?|
| `auth` | `/api` | auth | API Key 楠岃瘉 |
| `memory` | `/memory` | memory | 璁板繂 CRUD锛? 绔偣锛?|
| `search` | `/search` | search | 娣卞害鎼滅储 + SearXNG |
| `stt` | `/stt` | stt | 璇煶璇嗗埆 |
| `tts` | `/tts` | tts | 璇煶鍚堟垚 + 璇煶瀵硅瘽 |
| `openclaw` | `/openclaw` | openclaw | OpenClaw 妗ユ帴 |
| `mcp_proxy` | (鏃犲墠缂€) | mcp | MCP 宸ュ叿浠ｇ悊锛?3 schema锛?|
| `hybrid` | (鏃犲墠缂€) | hybrid | UI-TARS + 鏂囨。瑙ｆ瀽 |
| `monitor` | `/monitor` | monitor | 绯荤粺鐩戞帶 |
| `tasks` | `/tasks` | tasks | 瀹氭椂浠诲姟缂栨帓 |
| `prompts` | `/prompts` | prompts | 绯荤粺鎻愮ず璇嶇鐞?|
| `metrics` | `/metrics` | metrics | 鎬ц兘鎸囨爣 |
| `cloud_drive` | `/cloud_drive` | cloud_drive | 浜戠洏瀛樺偍 |
| `sentinel` | (鍐呴儴 `/sentinel`) | sentinel | OSINT 鎯呮姤绯荤粺 |
| `langgraph` | `/langgraph` | langgraph | ReAct Agent |
| `visualization` | (鍐呴儴 `/visualization`) | visualization | 鑺傜偣鍥捐氨浜嬩欢鎬荤嚎 |

### 23.5 SENTINEL 鐗规畩鍚姩

```python
# MCP Tool Server 鍦?daemon 绾跨▼涓惎鍔紙绔彛 8003锛?if cfg.SENTINEL_ENABLED:
    import threading
    from sentinel.services.mcp_server import run_mcp_server
    t = threading.Thread(target=run_mcp_server, daemon=True)
    t.start()
```

### 23.6 鍚姩浜嬩欢

```python
@app.on_event("startup")
async def startup_event():
    # 鍒濆鍖栨棩蹇楃郴缁?    setup_logging(cfg.LOG_LEVEL)
    logger.info("=" * 60)
    logger.info("Crowl Server 鍚姩涓?..")

    # 棰勭儹妯″瀷绠＄悊鍣?    await model_manager.warmup()

    # 鍒濆鍖?PostgreSQL 杩炴帴姹?    await postgres_pool.init()

    logger.info("Crowl Server 鍚姩瀹屾垚")
```

### 23.7 鏈嶅姟鍣ㄧ鍙?
- **涓绘湇鍔?*锛歚0.0.0.0:9000`锛團astAPI + uvicorn锛?- **LM Studio**锛歚127.0.0.1:1234`锛堟ā鍨嬫帹鐞嗭級
- **SearXNG**锛歚8888`锛堝厓鎼滅储锛?- **PostgreSQL**锛歚5432`锛堟暟鎹簱锛?- **ChromaDB**锛氾紙宓屽叆寮忥紝鏃犵嫭绔嬬鍙ｏ級
- **SENTINEL MCP**锛歚8003`锛圤SINT 宸ュ叿鏈嶅姟锛?- **SENTINEL LLM**锛歚8005-8008`锛? 涓?llama.cpp 瀹炰緥锛?- **OpenClaw Gateway**锛歚18789`
- **瀹㈡埛绔悗绔?*锛歚127.0.0.1:8001`锛圵indows 绔級

---

## 24. 鏈嶅姟鍣ㄩ厤缃郴缁?
### 24.1 妯″潡姒傝

**鏂囦欢**锛歚server/backend/config.py`锛?60 琛岋級

鏈嶅姟鍣ㄩ厤缃泦涓鐞嗭紝鏀寔鐜鍙橀噺瑕嗙洊銆?
### 24.2 鏍稿績閰嶇疆椤?
```python
# ============ LM Studio ============
LMSTUDIO_BASE_URL = "http://127.0.0.1:1234/v1"
LMSTUDIO_API_KEY = "lm-studio"
LMSTUDIO_MODEL = "qwen3.6@iq4_xs"        # 涓绘ā鍨?LMSTUDIO_PORT = 1234
LMSTUDIO_TTL = 6048800                    # 7 澶╋紙闃叉鑷姩鍗歌浇锛?LMSTUDIO_CONTEXT_LENGTH = 262144          # 256K tokens
LMSTUDIO_PARALLEL = 1                     # 鍗?slot锛堝唴瀛樼害鏉燂級
LLAMA_SERVER_MAX_COUNT = 1                # 鏈€澶у苟鍙戣姹?
# ============ PostgreSQL ============
PG_DSN = "postgresql://crowl:password@localhost:5432/crowl"
PG_POOL_MIN = 2
PG_POOL_MAX = 10
PG_COMMAND_TIMEOUT = 30

# ============ SearXNG ============
SEARXNG_URL = "http://127.0.0.1:8888"
SEARXNG_TIMEOUT = 30

# ============ 鎼滅储杈呭姪妯″瀷 ============
SEARCH_ASSISTANT_MODEL = None  # 澶嶇敤涓绘ā鍨嬶紝涓婁笅鏂囬殧绂?
# ============ ChromaDB ============
CHROMA_PERSIST_DIR = "./data/chromadb"
EMBEDDING_MODEL = "BAAI/bge-m3"
EMBEDDING_DIM = 1024

# ============ Whisper ============
WHISPER_MODEL = "base"
WHISPER_DEVICE = "cpu"
WHISPER_COMPUTE_TYPE = "int8"
WHISPER_LANGUAGE = "zh"

# ============ ChatTTS ============
CHATTTS_DEVICE = "cpu"
CHATTTS_SPEAKER_SEED = 42
CHATTTS_SPEED = 1.0
CHATTTS_TEMPERATURE = 0.3
CHATTTS_MODEL_DIR = "./data/chattts_model"

# ============ OpenClaw ============
OPENCLAW_ENABLED = True
OPENCLAW_CLI_PATH = "node"
OPENCLAW_SCRIPT = "/root/openclaw/openclaw.mjs"
OPENCLAW_TIMEOUT = 180
OPENCLAW_AGENT_ID = "main"
OPENCLAW_GATEWAY_TOKEN = ""
OPENCLAW_HOME = "/root/openclaw"
OPENCLAW_GATEWAY_PORT = 18789

# ============ SENTINEL-OSINT ============
SENTINEL_ENABLED = False
SENTINEL_PG_DSN = "postgresql://postgres:password@localhost:5432/osint"
SENTINEL_REDIS_URL = "redis://localhost:6379/3"
SENTINEL_RATE_LIMIT = 60  # 姣?case 姣忓垎閽?
# ============ API Key ============
API_KEY = "password"  # 榛樿 API Key

# ============ 鏃ュ織 ============
LOG_LEVEL = "INFO"

# ============ 浜戠洏 ============
CLOUD_DRIVE_ROOT = "/root/cloud_drive"
CLOUD_DRIVE_MAX_SIZE = 10 * 1024 * 1024 * 1024  # 10GB

# ============ 閮ㄧ讲 ============
DEPLOY_SERVER = "xx.xx.xx.xx"
DEPLOY_SSH_PORT = 22
DEPLOY_SSH_USER = "root"
DEPLOY_CONCURRENT = 16  # SSH 骞跺彂涓婁紶鏁?```

### 24.3 TTL 涓庝笂涓嬫枃闀垮害鏉冭　

```python
# LM Studio TTL = 6048800 绉掞紙7 澶?+ 800 绉掔紦鍐诧級
# 鏄惧瓨/涓婁笅鏂囨潈琛★細
# - ctx=262144 (256K) 鍗犵敤绾?4-6GB 鏄惧瓨锛堝彇鍐充簬妯″瀷锛?# - KV cache 榛樿 f16锛屽彲鎵嬪姩璁句负 Q8_0 鑺傜渷 50% 鏄惧瓨
# - parallel=1 纭繚鍗?slot锛岄伩鍏嶆樉瀛樻孩鍑?# - TTL=7澶?闃叉 LM Studio 绌洪棽鑷姩鍗歌浇妯″瀷
LMSTUDIO_TTL = 6048800
LMSTUDIO_CONTEXT_LENGTH = 262144
```

---

## 25. LM Studio 妯″瀷绠＄悊

### 25.1 妯″潡姒傝

**鏂囦欢**锛歚server/backend/model_manager.py`锛?74 琛岋級

绠＄悊 LM Studio 妯″瀷鐢熷懡鍛ㄦ湡锛屽寘鎷姞杞姐€佸嵏杞姐€佸垏鎹€佸仴搴锋鏌ャ€佽繘绋嬫竻鐞嗐€?
### 25.2 鏍稿績绫?
```python
class ModelManager:
    """LM Studio 妯″瀷鐢熷懡鍛ㄦ湡绠＄悊"""

    def __init__(self):
        self._current_model = None       # 褰撳墠鍔犺浇鐨勬ā鍨?        self._default_model = cfg.LMSTUDIO_MODEL  # "qwen3.6@iq4_xs"
        self._lock = threading.RLock()
        self._lmstudio_process = None    # LM Studio 杩涚▼
        self._activity = {}              # chat_activity 鐘舵€?```

### 25.3 妯″瀷鍔犺浇

```python
async def load_model(self, model_name: str, context_length: int = None,
                     ttl: int = None, parallel: int = 1) -> bool:
    """鍔犺浇鎸囧畾妯″瀷鍒?LM Studio"""
    # 鏋勯€犲姞杞借姹?    payload = {
        "model": model_name,
        "context_length": context_length or cfg.LMSTUDIO_CONTEXT_LENGTH,
        "ttl": ttl or cfg.LMSTUDIO_TTL,
        "parallel": parallel,
    }
    # POST http://127.0.0.1:1234/v1/models/load
    ...

async def unload_model(self, model_name: str) -> bool:
    """鍗歌浇妯″瀷"""
    # POST http://127.0.0.1:1234/v1/models/unload
    ...
```

### 25.4 妯″瀷鍒囨崲锛圲I-TARS 鏀寔锛?
```python
async def switch_to_model(self, model_name: str) -> bool:
    """鍒囨崲鍒版寚瀹氭ā鍨嬶紙鍗歌浇褰撳墠 + 鍔犺浇鏂版ā鍨嬶級"""
    if self._current_model == model_name:
        return True
    if self._current_model:
        await self.unload_model(self._current_model)
    return await self.load_model(model_name)

async def restore_default_model(self) -> bool:
    """鎭㈠榛樿妯″瀷"""
    return await self.switch_to_model(self._default_model)
```

**UI-TARS 鍒囨崲娴佺▼**锛?
```
1. switch_to_model("ui-tars-7b")     鈫?鍗歌浇 qwen3.6锛屽姞杞?ui-tars
2. 璋冪敤 LM Studio 瑙嗚鎺ㄧ悊            鈫?鎴浘 + 鎸囦护 鈫?Action
3. restore_default_model()           鈫?鍗歌浇 ui-tars锛屾仮澶?qwen3.6
```

### 25.5 鍋ュ悍妫€鏌?
```python
async def health_check(self) -> dict:
    """妫€鏌?LM Studio 鍋ュ悍鐘舵€?""
    # GET http://127.0.0.1:1234/v1/models
    return {
        "available": ...,
        "loaded_models": [...],
        "current_model": self._current_model,
    }
```

### 25.6 杩涚▼娓呯悊

```python
def cleanup_lmstudio_processes(self):
    """娓呯悊娈嬬暀鐨?LM Studio 杩涚▼"""
    # 鎵弿 llama.cpp / lmstudio 杩涚▼
    # 浼橀泤缁堟锛圫IGTERM锛?    # 绛夊緟 5 绉?    # 寮哄埗缁堟锛圫IGKILL锛?```

### 25.7 chat_activity 鍗忚皟

鐢变簬 LM Studio `parallel=1`锛堝崟 slot锛夛紝闇€瑕佸崗璋冧富瀵硅瘽涓庡畾鏃朵换鍔＄殑璧勬簮绔炰簤锛?
```python
async def acquire_chat_slot(self, task_id: str, timeout: int = 300) -> bool:
    """鑾峰彇鑱婂ぉ slot锛堢瓑寰呭綋鍓嶈姹傚畬鎴愶級"""

async def release_chat_slot(self, task_id: str):
    """閲婃斁鑱婂ぉ slot"""
```

### 25.8 棰勭儹

```python
async def warmup(self):
    """鍚姩鏃堕鐑ā鍨?""
    # 1. 娓呯悊娈嬬暀杩涚▼
    self.cleanup_lmstudio_processes()
    # 2. 鍔犺浇榛樿妯″瀷
    await self.load_model(self._default_model)
    # 3. 鍙戦€佹祴璇曡姹傜‘璁ゅ彲鐢?    ...
```

---

## 26. 鏈嶅姟鍣ㄥ璇濊矾鐢?
### 26.1 妯″潡姒傝

**鏂囦欢**锛歚server/backend/chat/router.py`锛?363 琛岋級

鎻愪緵 6 涓璇濈鐐癸紝鏀寔 SSE 娴佸紡鍝嶅簲銆佸伐鍏疯皟鐢ㄥ惊鐜€佷笂涓嬫枃鍘嬬缉銆?
### 26.2 绔偣鍒楄〃

| 绔偣 | 鏂规硶 | 鍔熻兘 |
|------|------|------|
| `/chat/action` | POST | 涓诲璇濈鐐癸紙SSE 娴佸紡 + 宸ュ叿璋冪敤锛?|
| `/chat/stream` | POST | 绾祦寮忓璇濓紙鏃犲伐鍏凤級 |
| `/chat` | POST | 闈炴祦寮忓璇濓紙宸插純鐢紝杩斿洖 422锛?|
| `/chat/history` | GET | 鑾峰彇瀵硅瘽鍘嗗彶 |
| `/chat/context` | GET | 鑾峰彇涓婁笅鏂囧帇缂╅瑙?|
| `/chat/clear` | POST | 娓呯┖瀵硅瘽鍘嗗彶 |

### 26.3 /chat/action 绔偣

```python
@router.post("/chat/action")
async def chat_action(request: Request):
    """涓诲璇濈鐐癸紙SSE 娴佸紡 + 宸ュ叿璋冪敤寰幆锛?""
    body = await request.json()
    message = body.get("message", "")
    images = body.get("images", [])
    enable_tools = body.get("enable_tools", True)
    timestamp = body.get("timestamp")  # 瀹㈡埛绔湰鍦版椂闂?
    async def event_generator():
        # 1. 鑾峰彇鑱婂ぉ slot
        yield _sse({"status": "thinking"})

        # 2. 鏋勫缓娑堟伅
        messages = await build_messages(message, images, timestamp)

        # 3. 宸ュ叿璋冪敤寰幆
        while True:
            # 璋冪敤 LLM
            async for event in llm_client.chat_stream(messages, tools=tool_schemas):
                if event["type"] == "thinking_chunk":
                    yield _sse({"thinking_chunk": event["content"]})
                elif event["type"] == "reply_chunk":
                    yield _sse({"reply_chunk": event["content"]})
                elif event["type"] == "tool_call":
                    yield _sse({"tool_call": event})

            # 4. 濡傛灉鏈夊伐鍏疯皟鐢紝鎵ц宸ュ叿
            if tool_calls:
                for tc in tool_calls:
                    yield _sse({"tool_start": tc})
                    result = await execute_tool(tc)
                    yield _sse({"tool_result": result})
                    messages.append({"role": "tool", "content": result})
                # 缁х画寰幆锛岃 LLM 鍩轰簬宸ュ叿缁撴灉鍥炲
            else:
                break

        # 5. 淇濆瓨鍘嗗彶
        await save_history(message, reply, timestamp)
        yield _sse({"done": True})

    return StreamingResponse(event_generator(), media_type="text/event-stream")
```

### 26.4 瀹㈡埛绔椂闂存埑

```python
# /chat/action, /chat, /chat/stream 蹇呴』鎺ュ彈 timestamp 鍙傛暟
# 鍓嶇鐢熸垚 YYYY-MM-DD HH:MM:SS 鏍煎紡鐨勬湰鍦版椂闂?timestamp = body.get("timestamp")
if not timestamp:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
```

### 26.5 涓婁笅鏂囧帇缂?
```python
async def build_messages(message, images, timestamp):
    """鏋勫缓娑堟伅鏁扮粍锛堝惈涓婁笅鏂囧帇缂╋級"""
    # 1. 鍔犺浇鍘嗗彶
    history = await postgres_pool.load_chat_history()

    # 2. 浼扮畻 token
    total_tokens = estimate_tokens(history)

    # 3. 鍒嗙骇鍘嬬缉
    if total_tokens > CONTEXT_WINDOW * 0.6:
        # Level 2: 鍒犻櫎 <think> + 鍘嬬缉 tool 缁撴灉
        history = compress_level2(history)
    elif total_tokens > CONTEXT_WINDOW * 0.1:
        # Level 1: 鍘嬬缉 tool 缁撴灉
        history = compress_level1(history)

    # 4. 鏋勫缓鏈€缁?messages
    messages = [{"role": "system", "content": system_prompt}]
    messages += history
    messages.append({"role": "user", "content": message})
    return messages
```

### 26.6 SSE 浜嬩欢绫诲瀷

| 浜嬩欢瀛楁 | 绫诲瀷 | 璇存槑 |
|---------|------|------|
| `status` | string | 鐘舵€佹洿鏂帮紙thinking/local_fallback 绛夛級 |
| `thinking_chunk` | string | 鎬濊€冭繃绋嬬墖娈?|
| `reply_chunk` | string | 鍥炲鏂囨湰鐗囨 |
| `tool_call` | object | 宸ュ叿璋冪敤璇锋眰 |
| `tool_start` | object | 宸ュ叿寮€濮嬫墽琛?|
| `tool_result` | object | 宸ュ叿鎵ц缁撴灉 |
| `done` | bool | 瀵硅瘽瀹屾垚 |
| `error` | string | 閿欒淇℃伅 |

### 26.7 deep_search 涓婁笅鏂囬殧绂?
```python
# deep_search 澶嶇敤涓绘ā鍨?qwen3.6锛屼絾浣跨敤鐙珛鐨?messages 鏁扮粍
# 閬垮厤姹℃煋涓诲璇濅笂涓嬫枃
SEARCH_ASSISTANT_MODEL = None  # 涓嶄娇鐢ㄧ嫭绔嬫ā鍨?
async def deep_search_with_isolation(query):
    """娣卞害鎼滅储锛堜笂涓嬫枃闅旂锛?""
    search_messages = []  # 鐙珛 messages
    # 澶氳疆鎼滅储 + LLM 鏀瑰啓
    ...
```

---

## 27. 鏈嶅姟鍣?LLM 瀹㈡埛绔?
### 27.1 妯″潡姒傝

**鏂囦欢**锛歚server/backend/llm/client.py`锛?137 琛岋級
**杈呭姪鏂囦欢**锛歚server/backend/llm/stream_parser.py`锛?55 琛岋級

鏃犵姸鎬?LLM 瀹㈡埛绔紝鏀寔娴佸紡鍝嶅簲銆佸伐鍏疯皟鐢ㄨ凯浠ｃ€佹€濊€冭繃绋嬭В鏋愩€?
### 27.2 LLMClient

```python
class LLMClient:
    """鏃犵姸鎬?LLM 瀹㈡埛绔紙姣忔璋冪敤浼犲叆瀹屾暣 messages锛?""

    def __init__(self):
        self.base_url = cfg.LMSTUDIO_BASE_URL
        self.api_key = cfg.LMSTUDIO_API_KEY
        self.model = cfg.LMSTUDIO_MODEL
        self.timeout = cfg.LMSTUDIO_TIMEOUT
        self.client = openai.OpenAI(base_url=self.base_url, api_key=self.api_key)
```

### 27.3 娴佸紡瀵硅瘽

```python
def chat_stream(self, messages: List[Dict], tools: List[Dict] = None,
                temperature: float = 0.7, max_tokens: int = 32768):
    """娴佸紡瀵硅瘽锛堢敓鎴愬櫒锛?""
    parser = StreamThinkParser()

    response = self.client.chat.completions.create(
        model=self.model,
        messages=messages,
        tools=tools,
        temperature=temperature,
        max_tokens=max_tokens,
        stream=True,
        extra_body={"chat_template_kwargs": {"enable_thinking": True}}
    )

    for chunk in response:
        delta = chunk.choices[0].delta

        # 鎬濊€冭繃绋?        reasoning = getattr(delta, "reasoning_content", None)
        if reasoning:
            yield {"type": "thinking_chunk", "content": reasoning}

        # 鍥炲鍐呭
        content = delta.content or ""
        if content:
            thinking_part, reply_part = parser.feed(content)
            if thinking_part:
                yield {"type": "thinking_chunk", "content": thinking_part}
            if reply_part:
                yield {"type": "reply_chunk", "content": reply_part}

        # 宸ュ叿璋冪敤
        if delta.tool_calls:
            for tc in delta.tool_calls:
                yield {"type": "tool_call", "content": tc}
```

### 27.4 StreamThinkParser

**鏂囦欢**锛歚server/backend/llm/stream_parser.py`锛?55 琛岋級

SSE 鎬濊€冩祦瑙ｆ瀽鐘舵€佹満锛屽鐞嗕袱绉嶆€濊€冩潵婧愶細

```python
class StreamThinkParser:
    """娴佸紡瑙ｆ瀽 <think>...</think> 鏍囩鍜?reasoning_content"""

    def __init__(self):
        self.state = "initial"   # initial / thinking / replying
        self.pending = ""        # 璺?chunk 缂撳啿

    def feed(self, text: str, reasoning: str = None) -> Tuple[str, str]:
        """杩斿洖 (thinking_part, reply_part)"""
        # 浼樺厛澶勭悊 reasoning_content锛堢嫭绔嬪瓧娈碉級
        # 鐒跺悗澶勭悊 content 涓殑 <think> 鏍囩
        ...
```

### 27.5 宸ュ叿璋冪敤寰幆

```python
async def chat_with_tools(self, messages, tools, max_rounds=10):
    """宸ュ叿璋冪敤寰幆锛堟渶澶?max_rounds 杞級"""
    for round in range(max_rounds):
        tool_calls = []
        reply_text = ""

        for event in self.chat_stream(messages, tools):
            if event["type"] == "reply_chunk":
                reply_text += event["content"]
            elif event["type"] == "tool_call":
                tool_calls.append(event["content"])

        if not tool_calls:
            return reply_text  # 鏃犲伐鍏疯皟鐢紝杩斿洖鏈€缁堝洖澶?
        # 娣诲姞 assistant 娑堟伅锛堝惈 tool_calls锛?        messages.append({"role": "assistant", "content": reply_text,
                         "tool_calls": tool_calls})

        # 鎵ц鎵€鏈夊伐鍏疯皟鐢?        for tc in tool_calls:
            result = await execute_tool(tc.function.name, tc.function.arguments)
            messages.append({"role": "tool", "tool_call_id": tc.id,
                             "content": result})

    return reply_text  # 杈惧埌鏈€澶ц疆鏁帮紝杩斿洖
```

### 27.6 max_tokens 璁剧疆

```python
# max_tokens 蹇呴』璁剧疆涓?32768锛岄槻姝㈠伐鍏疯皟鐢ㄦ椂鎴柇
LLM_MAX_TOKENS = 32768
```

### 27.7 qwen3.6 thinking 妯″紡鎺у埗

```python
# qwen3.6 闇€瑕佹樉寮?extra_body 鍙傛暟鎺у埗鎬濊€冩ā寮?extra_body = {
    "chat_template_kwargs": {
        "enable_thinking": True  # 鎴?False
    }
}
```

---

## 28. 鏈嶅姟鍣?MCP 浠ｇ悊

### 28.1 妯″潡姒傝

**鏂囦欢**锛歚server/backend/mcp_proxy/router.py`锛?126 琛岋級

MCP 宸ュ叿浠ｇ悊璺敱锛屾彁渚?23 涓伐鍏?schema锛岄€氳繃 HMAC 绛惧悕鐨?WebSocket 涓庡鎴风 MCP Server 閫氫俊銆?
### 28.2 宸ュ叿 Schema

23 涓伐鍏?schema 瑕嗙洊锛?
| 绫诲埆 | 宸ュ叿 | 鏁伴噺 |
|------|------|------|
| 妗岄潰鎿嶄綔 | screenshot, execute_action, execute_command | 3 |
| 鏂囦欢绠＄悊 | read_file, write_file, list_directory, create_file | 4 |
| Claude Code | claude_create_session, claude_send_message, claude_code | 3 |
| 娴忚鍣?| browser_use_run_task, browser_use_quick_* | 2 |
| 鎼滅储 | web_search, deep_search | 2 |
| 闊充箰 | search_music, play_music, stop_music, ... | 6 |
| 鏂囨。 | parse_document, office_cli | 2 |
| OpenClaw | openclaw_chat | 1 |

### 28.3 宸ュ叿璋冪敤娴佺▼

```
LLM tool_call
    鈹?    鈻?mcp_proxy/router.py
    鈹?    鈹溾攢鈹€ 1. 楠岃瘉宸ュ叿 schema
    鈹?    鈹溾攢鈹€ 2. HMAC 绛惧悕 WebSocket 娑堟伅
    鈹?  鈹斺攢鈹€ 鍙戦€佸埌瀹㈡埛绔?MCP Server
    鈹?    鈹溾攢鈹€ 3. 绛夊緟鍝嶅簲锛堣秴鏃?300s锛?    鈹?    鈹斺攢鈹€ 4. 杩斿洖宸ュ叿缁撴灉缁?LLM
```

### 28.4 Claude Code 宸ュ叿缈昏瘧

```python
# claude_code 宸ュ叿璋冪敤闇€瑕佺炕璇戯細
# - claude_code 涓嶅甫 session_id 鈫?claude_create_session锛坢essage 鈫?first_message锛?# - claude_code 甯?session_id 鈫?claude_send_message锛堜繚鐣?message锛?
async def _sync_call_claude_code(self, args):
    if "session_id" not in args:
        # 鍒涘缓鏂颁細璇?        return await claude_create_session(
            first_message=args.get("message", "")
        )
    else:
        # 鍙戦€佹秷鎭埌宸叉湁浼氳瘽
        return await claude_send_message(
            session_id=args["session_id"],
            message=args.get("message", "")
        )
```

### 28.5 瓒呮椂閰嶇疆

```python
# 宸ュ叿鎵ц瓒呮椂
TOOL_EXECUTOR_TIMEOUT = 600  # claude_code 600s
MCP_TOOL_TIMEOUT = 300       # 鏅€?MCP 宸ュ叿 300s
```

---

## 29. 鏈嶅姟鍣ㄨ蹇嗙郴缁?
### 29.1 妯″潡姒傝

**鐩綍**锛歚server/backend/memory/`

| 鏂囦欢 | 琛屾暟 | 鐢ㄩ€?|
|------|------|------|
| `memory_manager.py` | 鈥?| 璁板繂绠＄悊鍣?|
| `router.py` | 鈥?| 璁板繂 API 璺敱锛? 绔偣锛?|
| `vector_store.py` | 鈥?| ChromaDB 鍚戦噺瀛樺偍 |
| `embedding_helper.py` | 鈥?| BAAI/bge-m3 宓屽叆 |
| `extractor.py` | 鈥?| 璁板繂鎻愬彇鍣?|

### 29.2 璁板繂 API 绔偣

| 绔偣 | 鏂规硶 | 鍔熻兘 |
|------|------|------|
| `/memory/search` | POST | 妫€绱㈢浉鍏宠蹇?|
| `/memory/add` | POST | 娣诲姞璁板繂 |
| `/memory/list` | GET | 鍒楀嚭鎵€鏈夎蹇?|
| `/memory/delete/{id}` | DELETE | 鍒犻櫎鎸囧畾璁板繂 |
| `/memory/clear` | POST | 娓呯┖鎵€鏈夎蹇?|
| `/memory/stats` | GET | 璁板繂缁熻 |
| `/memory/sync` | POST | 鍚屾瀹㈡埛绔蹇?|

### 29.3 璁板繂鎻愬彇

```python
class MemoryExtractor:
    """浠庡璇濅腑鎻愬彇璁板繂"""

    async def extract(self, user_message, assistant_reply):
        """鎻愬彇璁板繂锛堣皟鐢?LLM锛?""
        prompt = f"""
        浠庝互涓嬪璇濅腑鎻愬彇鍊煎緱闀挎湡璁板繂鐨勪俊鎭細
        鐢ㄦ埛: {user_message}
        鍔╂墜: {assistant_reply}

        鎻愬彇鏍煎紡: JSON 鏁扮粍锛屾瘡椤瑰惈 type/ content/ importance
        type: semantic(浜嬪疄) / episodic(浜嬩欢) / summary(鎽樿)
        """
        result = await llm_client.chat([
            {"role": "system", "content": prompt},
            {"role": "user", "content": "鎻愬彇璁板繂"}
        ])
        return parse_json(result)
```

### 29.4 鍚屾鏈哄埗

瀹㈡埛绔拰鏈嶅姟鍣ㄥ叡浜?ChromaDB 涓诲瓨鍌紝閫氳繃 `/memory/sync` 绔偣鍚屾锛?
```
瀹㈡埛绔蹇嗗彉鏇?鈫?POST /memory/sync 鈫?鏈嶅姟鍣?ChromaDB 鏇存柊
                                          鈹?                                          鈻?                                    涓嬫妫€绱㈡椂鐢熸晥
```

---

## 30. 鎼滅储绯荤粺

### 30.1 妯″潡姒傝

**鐩綍**锛歚server/backend/search/`

| 鏂囦欢 | 琛屾暟 | 鐢ㄩ€?|
|------|------|------|
| `deep_search.py` | 1282 | 娣卞害鎼滅储缂栨帓 |
| `searxng_client.py` | 567 | SearXNG 瀹㈡埛绔?|

### 30.2 SearXNG 閰嶇疆

**绔彛**锛歚http://127.0.0.1:8888`

**绂佺敤鐨勫紩鎿?*锛堥槻姝㈤獙璇佺爜鍜屽姞杞藉け璐ワ級锛?
- `sogou`锛堥獙璇佺爜闂锛?- `360search`锛堥獙璇佺爜闂锛?- `ahmia`锛堟殫缃戯紝鍔犺浇鎱級
- `torch`锛堟殫缃戯紝鍔犺浇鎱級

**Bing 鐗规畩澶勭悊**锛?
- `allow_redirects=True`锛圔ing 閲嶅畾鍚戯級
- 瑙ｆ瀽 `bing.com/ck/a` 璺宠浆閾炬帴

### 30.3 SearXNGClient

```python
class SearXNGClient:
    """SearXNG 鍏冩悳绱㈠鎴风"""

    def __init__(self):
        self.base_url = cfg.SEARXNG_URL  # http://127.0.0.1:8888
        self.timeout = cfg.SEARXNG_TIMEOUT  # 30s
        self.client = httpx.AsyncClient(timeout=self.timeout)

    async def search(self, query, categories="general", max_results=10):
        """鎵ц鎼滅储"""
        params = {
            "q": query,
            "format": "json",
            "categories": categories,
            "engines": "bing,google,baidu,brave",  # 鍚敤鐨勫紩鎿?        }
        response = await self.client.get(f"{self.base_url}/search", params=params)
        return self._parse_results(response.json(), max_results)
```

### 30.4 DeepSearch 缂栨帓

```python
class DeepSearch:
    """澶氳疆娣卞害鎼滅储缂栨帓"""

    async def search(self, query, max_rounds=3):
        """澶氳疆鎼滅储 + LLM 鏀瑰啓 + 缁撴灉鍚堟垚"""
        all_results = []
        current_query = query
        messages = []  # 鐙珛 messages锛堜笂涓嬫枃闅旂锛?
        for round in range(max_rounds):
            # 1. SearXNG 鎼滅储
            results = await searxng_client.search(current_query)
            all_results.extend(results)

            # 2. LLM 鍒嗘瀽缁撴灉 + 鐢熸垚涓嬩竴杞煡璇?            analysis = await self._analyze_and_refine(
                current_query, results, messages
            )

            if analysis["done"]:
                break  # 鎼滅储瀹屾垚

            current_query = analysis["next_query"]

        # 3. LLM 鍚堟垚鏈€缁堢瓟妗?        synthesis = await self._synthesize(query, all_results, messages)
        return synthesis
```

### 30.5 瀛愪簨浠舵帹閫?
```python
async def search_with_events(self, query):
    """鎼滅储 + 瀛愪簨浠跺疄鏃舵帹閫?""
    yield {"type": "search_start", "query": query}

    for round in range(max_rounds):
        results = await searxng_client.search(current_query)
        yield {"type": "search_round", "round": round, "results": results}

        analysis = await self._analyze_and_refine(...)
        yield {"type": "query_refined", "next_query": analysis["next_query"]}

    synthesis = await self._synthesize(...)
    yield {"type": "search_complete", "synthesis": synthesis}
```

---

## 31. 浠诲姟缂栨帓绯荤粺

### 31.1 妯″潡姒傝

**鐩綍**锛歚server/backend/tasks/`

| 鏂囦欢 | 琛屾暟 | 鐢ㄩ€?|
|------|------|------|
| `orchestrator.py` | 641 | 浠诲姟缂栨帓鍣?|
| `scheduler.py` | 鈥?| 瀹氭椂浠诲姟璋冨害鍣?|
| `router.py` | 鈥?| 浠诲姟 API 璺敱 |

### 31.2 TaskOrchestrator

```python
class TaskOrchestrator:
    """浠诲姟缂栨帓鍣紙宸ュ叿璋冪敤寰幆锛?""

    async def execute_task(self, task_id: str, message: str,
                           tools: List[Dict] = None):
        """鎵ц浠诲姟锛堟敮鎸佸伐鍏疯皟鐢ㄥ惊鐜級"""
        messages = [{"role": "user", "content": message}]

        # 鑾峰彇鑱婂ぉ slot锛堝崟 slot 鍗忚皟锛?        await model_manager.acquire_chat_slot(task_id)

        try:
            # 宸ュ叿璋冪敤寰幆
            for round in range(MAX_ROUNDS):
                result = await llm_client.chat_with_tools(messages, tools)
                if result["done"]:
                    break
                # 鎵ц宸ュ叿
                for tc in result["tool_calls"]:
                    tool_result = await self._execute_tool(tc)
                    messages.append({"role": "tool", "content": tool_result})

            # 淇濆瓨缁撴灉鍒?PostgreSQL
            await postgres_pool.save_task_result(task_id, result)
            return result
        finally:
            await model_manager.release_chat_slot(task_id)
```

### 31.3 Claude Code 闆嗘垚

```python
class TaskOrchestrator:
    async def _exec_claude_code(self, args):
        """鎵ц claude_code 宸ュ叿璋冪敤"""
        if "session_id" not in args:
            return await claude_create_session(
                first_message=args.get("message", "")
            )
        else:
            return await claude_send_message(
                session_id=args["session_id"],
                message=args.get("message", "")
            )
```

### 31.4 瀹氭椂浠诲姟璋冨害

```python
class TaskScheduler:
    """瀹氭椂浠诲姟璋冨害鍣紙PostgreSQL 鎸佷箙鍖栵級"""

    async def schedule_task(self, task_id, execute_at, message, tools=None):
        """璋冨害瀹氭椂浠诲姟"""
        await postgres_pool.save_scheduled_task(
            task_id, execute_at, message, tools
        )

    async def check_and_execute(self):
        """妫€鏌ュ埌鏈熶换鍔″苟鎵ц"""
        tasks = await postgres_pool.get_due_tasks()
        for task in tasks:
            await self.execute_task(task["id"], task["message"])
```

### 31.5 浠诲姟 API 绔偣

| 绔偣 | 鏂规硶 | 鍔熻兘 |
|------|------|------|
| `/tasks/create` | POST | 鍒涘缓浠诲姟 |
| `/tasks/list` | GET | 鍒楀嚭浠诲姟 |
| `/tasks/{id}` | GET | 鑾峰彇浠诲姟璇︽儏 |
| `/tasks/{id}/cancel` | POST | 鍙栨秷浠诲姟 |
| `/tasks/schedule` | POST | 璋冨害瀹氭椂浠诲姟 |

### 31.6 瀹氭椂浠诲姟瀹屾垚鎻愰啋

```python
# 瀹氭椂浠诲姟瀹屾垚鍚庯紝缁撴灉淇濆瓨鍒?chat_history 琛?# 鍓嶇浠ョ伆鑹插皬瀛楃郴缁熸彁绀烘柟寮忓睍绀猴細
# "鉁?瀹氭椂浠诲姟銆屾爣棰樸€嶅凡鎵ц 路 鏃堕棿鎴?

# 妯″瀷鎵ц杈撳嚭锛堝鎻愰啋娑堟伅锛変互鏅€氳亰澶╁洖澶嶆柟寮忓睍绀?# 閫氳繃 addBotMessage() 瀹炵幇
```

---

## 32. PostgreSQL 瀛樺偍灞?
### 32.1 妯″潡姒傝

**鏂囦欢**锛歚server/backend/storage/postgres.py`锛?00+ 琛岋級
**琛ㄥ畾涔?*锛歚server/backend/storage/schema.sql`锛?03 琛岋級

PostgreSQL 杩炴帴姹?+ 鏂矾鍣紝鏀寔 7 寮犺〃銆?
### 32.2 琛ㄧ粨鏋?
**schema.sql 瀹氫箟 7 寮犺〃**锛?
| 琛ㄥ悕 | 鐢ㄩ€?| 鍏抽敭瀛楁 |
|------|------|---------|
| `chat_history` | 瀵硅瘽鍘嗗彶 | id, role, content, timestamp, images, session_id |
| `chat_sessions` | 瀵硅瘽浼氳瘽 | session_id, title, created_at, updated_at |
| `memories` | 闀挎湡璁板繂 | id, type, content, embedding_id, importance, created_at |
| `scheduled_tasks` | 瀹氭椂浠诲姟 | task_id, message, execute_at, status, tools, result |
| `task_results` | 浠诲姟缁撴灉 | task_id, result, success, error, executed_at |
| `mcp_tool_stats` | MCP 宸ュ叿缁熻 | tool_name, total_calls, avg_duration, error_count |
| `audit_logs` | SENTINEL 瀹¤鏃ュ織 | id, case_id, api_key, endpoint, duration_ms, timestamp |

### 32.3 杩炴帴姹?
```python
class PostgresPool:
    """PostgreSQL 寮傛杩炴帴姹狅紙甯︽柇璺櫒锛?""

    def __init__(self):
        self._pool = None
        self._breaker = get_breaker("postgres", failure_threshold=5,
                                     reset_timeout=60.0)
        self._min_size = cfg.PG_POOL_MIN  # 2
        self._max_size = cfg.PG_POOL_MAX  # 10
        self._command_timeout = cfg.PG_COMMAND_TIMEOUT  # 30s

    async def init(self):
        """鍒濆鍖栬繛鎺ユ睜"""
        self._pool = await asyncpg.create_pool(
            dsn=cfg.PG_DSN,
            min_size=self._min_size,
            max_size=self._max_size,
            command_timeout=self._command_timeout,
        )

    async def execute(self, query, *args):
        """鎵ц鏌ヨ锛堟柇璺櫒淇濇姢锛?""
        return await self._breaker.call(
            self._execute_inner, query, *args
        )

    async def _execute_inner(self, query, *args):
        async with self._pool.acquire() as conn:
            return await conn.fetch(query, *args)
```

### 32.4 鏂矾鍣ㄤ繚鎶?
鎵€鏈?PostgreSQL 鎿嶄綔鍖呰９鍦ㄦ柇璺櫒涓細

- 杩炵画澶辫触 5 娆?鈫?鏂矾鍣ㄦ墦寮€锛?0 绉掞級
- 鏂矾鍣ㄦ墦寮€鏃舵姏 `CircuitOpenError`
- 60 绉掑悗杩涘叆鍗婂紑鐘舵€侊紝鍏佽 1 娆¤瘯鎺?- 璇曟帰鎴愬姛 鈫?鎭㈠ CLOSED
- 璇曟帰澶辫触 鈫?鍥炲埌 OPEN

### 32.5 鍐呭瓨闄嶇骇

PostgreSQL 涓嶅彲鐢ㄦ椂锛岄檷绾у埌鍐呭瓨瀛樺偍锛?
```python
async def save_chat_history_fallback(message, reply, timestamp):
    """PostgreSQL 涓嶅彲鐢ㄦ椂鐨勯檷绾ф柟妗?""
    # 鍐欏叆鍐呭瓨鍒楄〃
    _memory_history.append({"role": "user", "content": message, ...})
    _memory_history.append({"role": "assistant", "content": reply, ...})
    # 瑙﹀彂闄嶇骇閫氱煡
    degradation_manager.report_degradation(
        component="postgres",
        level=DegradationLevel.DEGRADED,
        message="PostgreSQL 涓嶅彲鐢紝闄嶇骇鍒板唴瀛樺瓨鍌?,
        fallback="鍐呭瓨瀛樺偍锛堥噸鍚悗涓㈠け锛?
    )
```

### 32.6 MCP 宸ュ叿缁熻

```sql
CREATE TABLE mcp_tool_stats (
    tool_name VARCHAR(100) PRIMARY KEY,
    total_calls INTEGER DEFAULT 0,
    success_count INTEGER DEFAULT 0,
    error_count INTEGER DEFAULT 0,
    avg_duration_ms FLOAT DEFAULT 0,
    recent_duration_ms FLOAT DEFAULT 0,
    recent_call_time TIMESTAMP,
    recent_result_summary TEXT
);
```

姣忔宸ュ叿璋冪敤鍚庢洿鏂扮粺璁★細

- 鎬昏皟鐢ㄦ鏁?- 鎴愬姛/閿欒娆℃暟
- 骞冲潎/鏈€杩戣€楁椂
- 鏈€杩戣皟鐢ㄦ椂闂?- 鏈€杩戠粨鏋滄憳瑕?
---

## 33. SENTINEL-OSINT 鎯呮姤绯荤粺

### 33.1 妯″潡姒傝

**鐩綍**锛歚server/backend/sentinel/`

SENTINEL-OSINT 鏄湇鍔″櫒绔嫭绔嬭繍琛岀殑澶?Agent 鎯呮姤璋冩煡瀛愮郴缁燂紝鍖呭惈 5 闃舵璋冩煡娴佺▼銆? 涓?LLM 瀹炰緥鍗忓悓銆丟PU 浜掓枼閿併€佽法婧愬疄浣撴秷姝х瓑鑳藉姏銆?
### 33.2 鏋舵瀯姒傝

```
鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?鈹?                 SENTINEL-OSINT                      鈹?鈹?                                                     鈹?鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?        鈹?鈹? 鈹?Writer   鈹? 鈹?Supervisor鈹? 鈹?Worker   鈹?        鈹?鈹? 鈹?32B GPU  鈹? 鈹?14B CPU  鈹? 鈹?8B CPU   鈹?        鈹?鈹? 鈹?:8005    鈹? 鈹?:8006    鈹? 鈹?:8007    鈹?        鈹?鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?        鈹?鈹?                                                     鈹?鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?        鈹?鈹? 鈹?VL Agent 鈹? 鈹?VRAG     鈹? 鈹?MCP Tool 鈹?        鈹?鈹? 鈹?8B GPU   鈹? 鈹?Agent    鈹? 鈹?Server   鈹?        鈹?鈹? 鈹?:8008    鈹? 鈹?         鈹? 鈹?:8003    鈹?        鈹?鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?        鈹?鈹?                                                     鈹?鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?     鈹?鈹? 鈹?澶栭儴鏈嶅姟                                    鈹?     鈹?鈹? 鈹?Neo4j(7687) Milvus(19530) CompreFace(3300)鈹?     鈹?鈹? 鈹?CLIP(8101) Whisper(8100) SearXNG(8888)    鈹?     鈹?鈹? 鈹?dump-hub(8001) Leaky(8002) ES(9200)       鈹?     鈹?鈹? 鈹?MongoDB(27017) Redis(6379) PostgreSQL(5432)鈹?    鈹?鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?     鈹?鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?```

### 33.3 5 闃舵璋冩煡娴佺▼

| 闃舵 | 鍚嶇О | 璇存槑 |
|------|------|------|
| 1 | Scope | 纭畾璋冩煡鑼冨洿鍜岀洰鏍?|
| 2 | Research | 澶氱嚎骞惰璋冩煡锛堢敤鎴峰悕鎼滅储銆侀偖绠辨鏌ャ€佸煙鍚嶄俊鎭€佺綉椤垫悳绱€佸巻鍙插揩鐓с€佹硠闇插簱銆佷汉鑴稿尮閰嶏級 |
| 3 | Reflect | 鍙嶆€濊皟鏌ョ粨鏋滐紝璇嗗埆淇℃伅缂哄彛 |
| 4 | Resolve | 璺ㄦ簮瀹炰綋娑堟锛圥ersonResolver 5 姝ヨ仛绫伙級 |
| 5 | Write | 鎶ュ憡鍚堟垚锛圵riter 32B 鐢熸垚缁撴瀯鍖?Markdown锛?|

### 33.4 4 涓?LLM 瀹炰緥

| 瑙掕壊 | 绔彛 | 妯″瀷 | GPU | 鐢ㄩ€?|
|------|------|------|-----|------|
| writer | 8005 | qwen3-32b | 鏄?| 鎶ュ憡鍚堟垚 |
| supervisor | 8006 | qwen3-14b | 鍚?| 鎵ц鎽樿銆佸弽鎬?|
| worker | 8007 | qwen3-8b | 鍚?| 骞惰璋冩煡 |
| vl | 8008 | qwen3-vl-8b | 鏄?| 瑙嗚鎺ㄧ悊 |

### 33.5 GPU 浜掓枼閿?
```python
class GPUMutex:
    """Redis 鍒嗗竷寮?GPU 浜掓枼閿侊紙RTX 4080S 16GB 鍗曞崱锛?""

    def __init__(self, redis_url="redis://localhost:6379/2",
                 lock_key="gpu_lock", default_timeout=300,
                 spin_interval=0.5):
        ...

    def acquire(self, holder="unknown", timeout=None):
        """闃诲鑾峰彇閿侊紙SETNX + EXPIRE锛?""

    def release(self, holder="unknown"):
        """閲婃斁閿侊紙浠呮寔鏈夎€呭彲閲婃斁锛?""

# 瑁呴グ鍣ㄧ敤娉?@gpu_locked(holder="vl_analyze_avatar", timeout=300)
def analyze_avatar(avatar_url, context=""):
    ...
```

Redis 涓嶅彲鐢ㄦ椂闄嶇骇涓烘棤閿佹ā寮忥紙璁板綍璀﹀憡锛屼笉闃诲涓氬姟锛夈€?
### 33.6 VLAgent锛堣瑙夋帹鐞嗭級

**鏂囦欢**锛歚sentinel/agents/vl_agent.py`锛?06 琛岋級

```python
class VLAgent:
    """澶氭ā鎬佽瑙夋帹鐞?Agent"""

    _VL_PORT = 8008
    _VL_MODEL = "qwen3-vl-8b"

    @gpu_locked(holder="vl_analyze_avatar", timeout=300)
    async def analyze_avatar(self, avatar_url, context=""):
        """澶村儚鍒嗘瀽 鈫?{description, estimated_location, confidence}"""

    @gpu_locked(holder="vl_analyze_screenshot", timeout=300)
    async def analyze_webpage_screenshot(self, screenshot_path, url, question=""):
        """鎴浘 OCR + 绾跨储鎻愬彇"""

    @gpu_locked(holder="vl_verify_face", timeout=300)
    async def verify_face_attribution(self, avatar_url, page_url):
        """澶村儚褰掑睘楠岃瘉"""

    @gpu_locked(holder="vl_multi_hop", timeout=300)
    async def multi_hop_search(self, avatar_url, initial_findings):
        """VRAG 澶氳烦閾捐矾"""
```

### 33.7 VRAGAgent锛堝姩鎬佽瑙?RAG锛?
**鏂囦欢**锛歚sentinel/agents/vrag_agent.py`锛?62 琛岋級

涓夋娉曟浛浠ｆ湸绱?CLIP+caption锛?
```
1. coarse_view(image)     鈫?CLIP 绮楃湅锛堟爣绛?+ 宓屽叆锛?2. roi_amplify(image)     鈫?ROI 鏀惧ぇ锛堜汉鑴?鏂囧瓧/Logo 鍖哄煙锛?3. ocr_fusion(image)      鈫?OCR 铻嶅悎锛圴L 妯″瀷绮剧粏璇嗗埆锛?```

鏈€澶?3 璺抽€掑綊鎼滅储锛屾瘡璺虫墽琛岋細coarse_view 鈫?roi_amplify 鈫?ocr_fusion 鈫?SearXNG 瀹炰綋鎼滅储 鈫?鍙栦笅涓€璺冲浘鐗囥€?
### 33.8 PersonResolver锛堣法婧愬疄浣撴秷姝э級

**鏂囦欢**锛歚sentinel/services/person_resolver.py`锛?09 琛岋級

5 姝ヨ仛绫绘祦绋嬶細

1. **绮剧‘鍒嗙粍**锛氭寜 email/username 鍒嗙粍
2. **妯＄硦鍚堝苟**锛歳apidfuzz 妯＄硦鍖归厤锛堥槇鍊?88锛?3. **浜鸿劯浜ゅ弶楠岃瘉**锛欳ompreFace embed 鈫?Milvus cosine锛堥槇鍊?0.15锛?4. **缃俊搴﹁绠?*锛歚0.3*婧愭暟/5 + 0.4*鏈夋硠闇?+ 0.3*鏈夊ご鍍廯锛堜笂闄?1.0锛?5. **鍐欏叆 Neo4j**锛歅erson + USES_EMAIL/REGISTERED_ON/APPEARS_IN/LEAKED_IN 鍏崇郴

### 33.9 WriterService锛堟姤鍛婂悎鎴愶級

**鏂囦欢**锛歚sentinel/agents/writer.py`锛?62 琛岋級

```python
class WriterService:
    """Qwen3-32B 鎶ュ憡鍚堟垚鏈嶅姟"""

    async def generate_report(self, brief, sub_results, person_clusters=None):
        """鐢熸垚 8 绔犺妭缁撴瀯鍖?Markdown 鐢诲儚鎶ュ憡
        - 韬唤/鍏宠仈璐﹀彿/缁勭粐/娉勯湶/浜鸿劯/鏃堕棿绾?缃俊搴?寮曠敤鏉ユ簮
        - 鍙ュ瓙绾?citation + 缃俊搴?        - temperature=0.5, max_tokens=4000
        """

    async def generate_executive_summary(self, full_report):
        """200 瀛椾互鍐呮墽琛屾憳瑕侊紙14B 妯″瀷锛?        - temperature=0.3, max_tokens=300
        """
```

### 33.10 鍚堣鎶ゆ爮涓棿浠?
**鏂囦欢**锛歚sentinel/middleware/ethical_guardrails.py`锛?46 琛岋級

5 姝ユ祦绋嬶細

1. 楠岃瘉 API Key锛圶-API-Key 鎴?Bearer锛?2. 妫€鏌?case 鏈夋晥鏈燂紙PostgreSQL锛屼笉鍙敤鏃堕檷绾ф斁琛岋級
3. 閫熺巼闄愬埗锛圧edis INCR + EXPIRE锛屾瘡 case 姣忓垎閽?60 娆★級
4. 寮傛鍐欏璁℃棩蹇楀埌 PostgreSQL audit_logs 琛?5. 瀹氭湡娓呯悊杩囨湡 case锛堟瘡灏忔椂锛屽垹闄?90 澶╁墠鏁版嵁锛?
### 33.11 MCP Tool Server

**鏂囦欢**锛歚sentinel/services/mcp_server.py`锛?35 琛岋級

8 涓?OSINT 宸ュ叿锛?
| 宸ュ叿 | 鍔熻兘 |
|------|------|
| search_person | 缁煎悎浜哄憳鎼滅储 |
| search_username | 鐢ㄦ埛鍚嶆悳绱紙maigret + sherlock锛?|
| check_email | 閭娉ㄥ唽妫€鏌ワ紙holehe锛?|
| search_domain | 鍩熷悕淇℃伅锛坱heharvester锛?|
| search_web | 缃戦〉鎼滅储锛圫earXNG锛?|
| search_wayback | 鍘嗗彶蹇収锛坵ayback锛?|
| leak_lookup | 娉勯湶搴撴煡璇?|
| face_match | 浜鸿劯鍖归厤锛圕ompreFace锛?|

绔彛 8003锛屾彁渚?`/tools/list` 鍜?`/tools/call` 绔偣銆?
### 33.12 鍘熺敓 Python 鏇夸唬 Docker

4 涓湇鍔′娇鐢ㄥ師鐢?Python 鏇夸唬 Docker 瀹瑰櫒锛?
| 鏂囦欢 | 绔彛 | 鏇夸唬 | 渚濊禆搴?|
|------|------|------|--------|
| `compreface_mock.py` | 3300 | CompreFace | face_recognition |
| `dump_hub_mock.py` | 8001 | dump-hub | Elasticsearch |
| `leaky_mock.py` | 8002 | Leaky | motor/pymongo |
| `clip_service.py` | 8101 | CLIP Docker | transformers |

---

## 34. LangGraph 闆嗘垚

### 34.1 妯″潡姒傝

**鐩綍**锛歚server/backend/langgraph/`

| 鏂囦欢 | 琛屾暟 | 鐢ㄩ€?|
|------|------|------|
| `tool_dispatcher.py` | 777 | 宸ュ叿璋冨害鍣?|
| `react_agent.py` | 243 | ReAct Agent |
| `checkpoint.py` | 283 | SqliteSaver 妫€鏌ョ偣 |

### 34.2 ReAct Agent

```python
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.sqlite import SqliteSaver

class CrowlReActAgent:
    """LangGraph ReAct Agent锛堜汉鍦ㄥ洖璺級"""

    def __init__(self):
        # SqliteSaver 鎸佷箙鍖栨鏌ョ偣
        self.checkpointer = SqliteSaver.from_conn_string(
            "./data/langgraph_checkpoints.db"
        )
        # 宸ュ叿璋冨害鍣?        self.tool_dispatcher = ToolDispatcher()
        # 鍒涘缓 Agent
        self.agent = create_react_agent(
            model=self._model_callable,
            tools=self.tool_dispatcher.get_langgraph_tools(),
            checkpointer=self.checkpointer,
        )
```

### 34.3 宸ュ叿璋冨害鍣?
```python
class ToolDispatcher:
    """灏?MCP 宸ュ叿閫傞厤涓?LangGraph 宸ュ叿鏍煎紡"""

    def get_langgraph_tools(self):
        """杩斿洖 LangGraph 鍏煎鐨勫伐鍏峰垪琛?""
        tools = []
        for schema in self._tool_schemas:
            tool = self._adapt_to_langgraph(schema)
            tools.append(tool)
        return tools

    async def execute(self, tool_name, arguments):
        """鎵ц宸ュ叿锛堝鎵樼粰 MCP 浠ｇ悊锛?""
        return await mcp_proxy.execute_tool(tool_name, arguments)
```

### 34.4 浜哄湪鍥炶矾

```python
# LangGraph 鏀寔涓柇鐐癸紙interrupt锛夛紝瀹炵幇浜哄湪鍥炶矾
# Agent 鍦ㄥ叧閿喅绛栫偣鏆傚仠锛岀瓑寰呯敤鎴风‘璁ゅ悗缁х画

agent.invoke(
    {"messages": [{"role": "user", "content": query}]},
    config={"configurable": {"thread_id": session_id},
            "interrupt_before": ["tools"]},
)
```

---

## 35. 娣峰悎鏋舵瀯璺敱

### 35.1 妯″潡姒傝

**鏂囦欢**锛歚server/backend/hybrid/router.py`锛?86 琛岋級

娣峰悎鏋舵瀯锛氬鎴风璐熻矗 IO锛堟埅鍥俱€佹枃浠朵笂浼犮€侀敭榧犳墽琛岋級锛屾湇鍔″櫒璐熻矗 GPU 鎺ㄧ悊锛圲I-TARS銆佹枃妗ｈВ鏋愶級銆?
### 35.2 UI-TARS 鎺ㄧ悊

```python
COMPUTER_USE_PROMPT = """
You are a GUI agent. You are given a screenshot and a task.
Action Space:
- click(x, y)
- left_double(x, y)
- right_single(x, y)
- drag(start_x, start_y, end_x, end_y)
- hotkey(key)
- type(text)
- scroll(x, y, direction)
- wait()
- finished()
"""

@router.post("/hybrid/ui_tars_infer")
async def ui_tars_infer(req: UITarsInferRequest):
    """UI-TARS 瑙嗚鎺ㄧ悊绔偣"""
    # 1. 鍒囨崲鍒?ui-tars 妯″瀷
    await model_manager.switch_to_model("ui-tars-7b")

    try:
        # 2. 璋冪敤 LM Studio 瑙嗚鎺ㄧ悊
        response = await lm_studio_chat(
            model="ui-tars-7b",
            messages=[{
                "role": "user",
                "content": [
                    {"type": "text", "text": COMPUTER_USE_PROMPT + req.instruction},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{req.screenshot}"}}
                ]
            }],
            temperature=req.temperature,  # 0.7
            max_tokens=req.max_tokens,     # 512
            timeout=300,                   # 5 鍒嗛挓瓒呮椂
        )
        return UITarsInferResponse(raw_output=response)
    finally:
        # 3. 鎭㈠涓绘ā鍨?        await model_manager.restore_default_model()
```

### 35.3 鏂囨。瑙ｆ瀽

```python
@router.post("/hybrid/parse_document")
async def parse_document(file: UploadFile, max_pages: int = 50,
                         backend: str = "auto"):
    """鏂囨。瑙ｆ瀽绔偣锛? 绾?fallback锛?""
    # 淇濆瓨涓存椂鏂囦欢
    tmp_path = save_temp_file(file)

    try:
        return await _parse_document_sync(tmp_path, backend, max_pages)
    finally:
        cleanup_temp_file(tmp_path)

async def _parse_document_sync(file_path, backend="auto", max_pages=50):
    """5 绾?fallback 鏂囨。瑙ｆ瀽"""
    backends = ["external_venv", "mineru", "docling",
                "python_docx", "pypdfium2", "pdfplumber"]

    for b in backends:
        if backend != "auto" and b != backend:
            continue
        try:
            result = await try_parse(file_path, b, max_pages)
            if result:
                return result
        except Exception as e:
            logger.warning(f"瑙ｆ瀽鍚庣 {b} 澶辫触: {e}")
            continue

    raise HTTPException(500, "鎵€鏈夋枃妗ｈВ鏋愬悗绔潎澶辫触")
```

**鏀寔 40+ 绉嶆枃浠舵墿灞曞悕**锛?pdf, .docx, .doc, .pptx, .ppt, .xlsx, .xls, .html, .htm, .txt, .md, .py, .js, .json 绛夈€?
---

## 36. 鍙鍖栦簨浠舵€荤嚎

### 36.1 妯″潡姒傝

**鏂囦欢**锛歚server/backend/visualization/event_bus.py`锛?80 琛岋級
**璺敱**锛歚server/backend/visualization/router.py`锛?15 琛岋級

鍏ㄥ眬鍗曚緥 `VisualizationBus` 缁存姢鑺傜偣鍥捐氨锛坣odes + edges锛夛紝閫氳繃 asyncio.Queue 鎺ㄩ€?SSE 浜嬩欢銆?
### 36.2 鑺傜偣绫诲瀷

| 绫诲瀷 | node_id 鏍煎紡 | 璇存槑 |
|------|-------------|------|
| main_agent | `"main-agent"` | 涓?Agent锛坉epth=0锛?|
| sub_agent | `"sub-agent-{agent_id[:8]}"` | 瀛?Agent锛坉epth=1+锛?|
| tool | `"tool-{uuid_hex[:8]}"` | 宸ュ叿璋冪敤 |

### 36.3 鑺傜偣鐘舵€?
| 鐘舵€?| 璇存槑 |
|------|------|
| running | 鎵ц涓?|
| done | 瀹屾垚 |
| error | 鍑洪敊 |

### 36.4 浜嬩欢绫诲瀷

| 浜嬩欢 | 璇存槑 |
|------|------|
| lifecycle | 鑺傜偣鐢熷懡鍛ㄦ湡锛堝紑濮?缁撴潫锛?|
| thinking_chunk | 鎬濊€冭繃绋嬬墖娈?|
| reply_chunk | 鍥炲鐗囨 |
| tool_start | 宸ュ叿寮€濮嬫墽琛?|
| tool_result | 宸ュ叿鎵ц缁撴灉 |
| done | 瀵硅瘽瀹屾垚 |
| sub_event | 瀛愪簨浠讹紙宓屽浜嬩欢娴侀€忎紶锛?|

### 36.5 SSE 绔偣

```python
@router.get("/visualization/events")
async def events_stream(request: Request):
    """SSE 瀹炴椂浜嬩欢娴?""
    queue = visualization_bus.subscribe()

    async def stream():
        # 鍏堝彂閫佸綋鍓嶅浘璋卞揩鐓?        yield _sse({"type": "snapshot", "graph": visualization_bus.get_graph()})

        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=15)
                yield _sse(event)
            except asyncio.TimeoutError:
                yield _sse({"type": "heartbeat"})  # 15 绉掑績璺?
    return StreamingResponse(stream(), media_type="text/event-stream")
```

### 36.6 鑺傜偣灞炴€?
```python
{
    "node_id": "tool-abc12345",
    "type": "tool",
    "name": "screenshot",
    "status": "done",
    "depth": 1,
    "parent_id": "main-agent",
    "thinking": "绱Н鐨勬€濊€冩枃鏈?,
    "reply": "绱Н鐨勫洖澶嶆枃鏈紙鎴?2000 瀛楃锛?,
    "tools_used": ["screenshot", "execute_action"],
    "token_speed": {"tokens_per_sec": 45.2},
    "context_usage": 0.35,
    "start_time": 1785380466.0,
    "end_time": 1785380470.5,
    "error": null  # 鎴栭敊璇俊鎭紙鎴?500 瀛楃锛?}
```

---

## 37. 浜戠洏绯荤粺

### 37.1 妯″潡姒傝

**鐩綍**锛歚server/backend/cloud_drive/`

| 鏂囦欢 | 琛屾暟 | 鐢ㄩ€?|
|------|------|------|
| `router.py` | 173 | FastAPI 璺敱 |
| `storage.py` | 455 | zstd-22 鍘嬬缉瀛樺偍 |

### 37.2 瀛樺偍

**瀛樺偍鏍圭洰褰?*锛歚/root/cloud_drive/`

| 璺緞 | 鐢ㄩ€?|
|------|------|
| `files/` | 瀹為檯鏂囦欢瀛樺偍锛坄.zst22` 鍚庣紑锛?|
| `metadata.json` | 鍏冩暟鎹紙鍘熷瓙鍐欙級 |
| `tmp/` | 涓存椂鐩綍 |

### 37.3 鍘嬬缉閰嶇疆

| 鍙傛暟 | 鍊?| 璇存槑 |
|------|-----|------|
| `CLIENT_ZSTD_LEVEL` | 15 | 瀹㈡埛绔帇缂╃瓑绾?|
| `SERVER_ZSTD_LEVEL` | 22 | 鏈嶅姟绔瓨鍌ㄥ帇缂╃瓑绾э紙`--ultra`锛?|
| `SERVER_THREADS` | 128 | 鏈嶅姟绔?zstd 绾跨▼鏁?|

### 37.4 涓婁紶娴佺▼锛? 姝ワ級

```
1. 寮傛鎺ユ敹 zstd-15 娴佸埌涓存椂鏂囦欢
   鈹斺攢鈹€ request.stream() 鈫?涓存椂鏂囦欢

2. zstd -d -T128 瑙ｅ帇
   鈹斺攢鈹€ 杩樺師鍘熷鏂囦欢

3. 璁＄畻鍘熷鏂囦欢 SHA256
   鈹斺攢鈹€ 4MB 鍧楀ぇ灏忔祦寮忚绠?
4. zstd -22 --ultra -T128 閲嶆柊鍘嬬缉涓?.zst22 瀛樺偍
   鈹斺攢鈹€ 鏈€缁堝瓨鍌ㄦ枃浠?```

### 37.5 涓嬭浇娴佺▼

鐩存帴娴佸紡浼犺緭 `.zst22` 鏂囦欢锛堟敮鎸?Range 璇锋眰锛夛紝瀹㈡埛绔敤 `zstd -d -T24` 瑙ｅ帇銆?
### 37.6 API 绔偣

| 绔偣 | 鏂规硶 | 鍔熻兘 |
|------|------|------|
| `/cloud_drive/health` | GET | 鍋ュ悍妫€鏌?|
| `/cloud_drive/upload/{filename}` | POST | 涓婁紶鏂囦欢 |
| `/cloud_drive/list` | GET | 鍒楀嚭鏂囦欢 |
| `/cloud_drive/download/{file_id}` | GET | 涓嬭浇鏂囦欢 |
| `/cloud_drive/{file_id}` | DELETE | 鍒犻櫎鏂囦欢 |
| `/cloud_drive/{file_id}` | PATCH | 閲嶅懡鍚?|
| `/cloud_drive/clear` | POST | 娓呯┖缃戠洏 |
| `/cloud_drive/quota` | GET | 閰嶉鏌ヨ |

### 37.7 鍏冩暟鎹?
```json
{
    "id": "abc123",
    "filename": "document.pdf",
    "owner": "default",
    "raw_size": 1048576,
    "compressed_size": 234567,
    "received_zst15_size": 345678,
    "sha256": "abcdef...",
    "upload_time": "2026-07-30 10:49:34",
    "zstd_level": 22
}
```

---

## 38. 璁よ瘉绯荤粺

### 38.1 妯″潡姒傝

**鏂囦欢**锛歚server/backend/auth/api_key.py`锛?8 琛岋級

API Key 鏍￠獙涓棿浠讹紝鍏ㄥ眬鎸傝浇銆?
### 38.2 APIKeyMiddleware

```python
class APIKeyMiddleware(BaseHTTPMiddleware):
    """API Key 鏍￠獙涓棿浠?""

    PUBLIC_PATHS = ("/docs", "/openapi.json", "/redoc", "/health",
                    "/docs/oauth2-redirect")

    async def dispatch(self, request, call_next):
        path = request.url.path

        # 鍏紑璺緞鏀捐
        if any(path.startswith(p) for p in self.PUBLIC_PATHS):
            return await call_next(request)

        # WebSocket 璺緞璺宠繃锛堢敱鍚?WS 绔偣鑷澶勭悊锛?        if path.startswith("/ws/"):
            return await call_next(request)

        # 鏍￠獙 API Key
        api_key = (request.headers.get("X-API-Key")
                   or self._extract_bearer(request))
        if api_key != cfg.API_KEY:
            return JSONResponse(
                status_code=403,
                content={"error": "Invalid API Key"}
            )

        return await call_next(request)
```

### 38.3 API Key 鏉ユ簮

| 鏉ユ簮 | Header | 鏍煎紡 |
|------|--------|------|
| 鐩存帴浼犻€?| `X-API-Key` | `password` |
| Bearer Token | `Authorization` | `Bearer password` |

### 38.4 WebSocket 璁よ瘉

WebSocket 璺緞 `/ws/` 璺宠繃涓棿浠舵牎楠岋紝鐢卞悇 WS 绔偣鑷澶勭悊锛?
```python
# 瀹㈡埛绔?WebSocket 杩炴帴鏃舵惡甯?# X-Device-Id: default-device锛堝尮閰嶆敞鍐岀殑璁惧 ID锛?```

---

## 39. 鏈嶅姟鍣?STT/TTS

### 39.1 鏈嶅姟鍣?STT

**鐩綍**锛歚server/backend/stt/`

| 鏂囦欢 | 琛屾暟 | 鐢ㄩ€?|
|------|------|------|
| `router.py` | 105 | STT API 璺敱 |
| `whisper_engine.py` | 181 | faster-whisper 寮曟搸 |

**绔偣**锛歚POST /stt/transcribe`

鏀寔涓ょ杈撳叆锛?1. multipart 鏂囦欢涓婁紶锛坄file` 瀛楁锛?2. JSON body base64锛坄audio_base64` 瀛楁锛?
**閰嶇疆**锛堜笌瀹㈡埛绔竴鑷达級锛?
| 鍙傛暟 | 鍊?|
|------|-----|
| 妯″瀷 | base |
| 璁惧 | cpu |
| 绮惧害 | int8 |
| 璇█ | zh |
| beam_size | 5 |
| vad_filter | True |
| HF 闀滃儚 | hf-mirror.com |

### 39.2 鏈嶅姟鍣?TTS

**鐩綍**锛歚server/backend/tts/`

| 鏂囦欢 | 琛屾暟 | 鐢ㄩ€?|
|------|------|------|
| `router.py` | 166 | TTS API 璺敱 |
| `chattts_engine.py` | 207 | ChatTTS 寮曟搸 |

**绔偣**锛?
| 绔偣 | 鏂规硶 | 鍔熻兘 |
|------|------|------|
| `/tts/synthesize` | POST | 鏂囨湰杞闊筹紙杩斿洖 base64 wav锛?|
| `/voice/chat` | POST | 瀹屾暣璇煶瀵硅瘽娴佺▼ |

**voice_chat 瀹屾暣娴佺▼**锛?
```
1. 鎺ユ敹闊抽鏂囦欢
2. STT 璇嗗埆 鈫?user_text
3. 璋冪敤 LLM 鐢熸垚鍥炲 鈫?reply_text + thinking
4. TTS 鍚堟垚鍥炲璇煶 鈫?audio_base64
5. 杩斿洖 {user_text, reply_text, thinking, audio_base64}
6. 淇濆瓨瀵硅瘽鍘嗗彶鍒?PostgreSQL
```

**閰嶇疆**锛堜笌瀹㈡埛绔竴鑷达級锛?
| 鍙傛暟 | 鍊?|
|------|-----|
| 璁惧 | cpu |
| 闊宠壊绉嶅瓙 | 42 |
| 璇€?| 1.0 |
| 娓╁害 | 0.3 |
| 閲囨牱鐜?| 24000 |

---

## 40. 閫氫俊鍗忚璇﹁В

### 40.1 瀹㈡埛绔?鈫?鏈嶅姟鍣?HTTP

**鍩虹 URL**锛歚http://xx.xx.xx.xx:9000`

**璇锋眰澶?*锛?
| Header | 鍊?| 璇存槑 |
|--------|-----|------|
| `Content-Type` | `application/json` | JSON 璇锋眰浣?|
| `X-API-Key` | `password` | API Key 璁よ瘉 |
| `X-Device-Id` | `default-device` | 璁惧鏍囪瘑 |
| `Authorization` | `Bearer password` | Bearer Token锛堝彲閫夛級 |

### 40.2 SSE 娴佸紡鍝嶅簲

**Content-Type**锛歚text/event-stream`

**鍝嶅簲澶?*锛?
```
Cache-Control: no-cache
Connection: keep-alive
X-Accel-Buffering: no
```

**浜嬩欢鏍煎紡**锛?
```
data: {"thinking_chunk": "鎬濊€冨唴瀹?}\n\n
data: {"reply_chunk": "鍥炲鍐呭"}\n\n
data: {"done": true}\n\n
```

### 40.3 MCP WebSocket 鍗忚

**杩炴帴 URL**锛歚ws://127.0.0.1:8001/ws/mcp`

**娑堟伅鏍煎紡**锛圝SON-RPC 2.0 over WebSocket锛夛細

```json
{
    "jsonrpc": "2.0",
    "method": "tools/call",
    "params": {
        "name": "screenshot",
        "arguments": {}
    },
    "id": "req-001",
    "auth": {
        "signature": "HMAC-SHA256 绛惧悕",
        "timestamp": 1785380466,
        "nonce": "闅忔満瀛楃涓?
    }
}
```

**HMAC 绛惧悕楠岃瘉**锛?
```python
# 绛惧悕鍐呭: method + timestamp + nonce + body
# 瀵嗛挜: 鍏变韩瀵嗛挜
# 绠楁硶: HMAC-SHA256
# 姣旇緝: hmac.compare_digest锛堝父閲忔椂闂达紝闃叉椂搴忔敾鍑伙級
# 鏃堕棿鎴冲宸? 卤60 绉掞紙闃查噸鏀炬敾鍑伙級
```

### 40.4 UE5 WebSocket 鍗忚

**杩炴帴 URL**锛歚ws://127.0.0.1:8765`锛圲E5 绔級

**娑堟伅绫诲瀷**锛?
| 绫诲瀷 | 鏂瑰悜 | 璇存槑 |
|------|------|------|
| `action` | 鍚庣鈫扷E5 | 瑙﹀彂瑙掕壊鍔ㄤ綔锛堝 `wave`, `bow`锛?|
| `state` | UE5鈫掑悗绔?| 鐘舵€佹洿鏂帮紙濡?`idle`, `talking`锛?|
| `expression` | 鍚庣鈫扷E5 | 琛ㄦ儏鎺у埗 |
| `position` | 鍙屽悜 | 浣嶇疆鍚屾 |

### 40.5 OpenClaw CLI 鍗忚

```bash
node openclaw.mjs agent --agent main --message "..." --json --timeout 180
```

**鐜鍙橀噺**锛?
| 鍙橀噺 | 璇存槑 |
|------|------|
| `OPENCLAW_STATE_DIR` | 鐘舵€佺洰褰?|
| `OPENCLAW_HOME` | 涓荤洰褰?|
| `OPENCLAW_CONFIG_PATH` | 閰嶇疆璺緞 |
| `OPENCLAW_GATEWAY_TOKEN` | Gateway 璁よ瘉 token |

---

## 41. 鏁版嵁娴佽瑙?
### 41.1 鏂囨湰瀵硅瘽鏁版嵁娴?
```
鐢ㄦ埛杈撳叆鏂囨湰
    鈹?    鈻?chat.js 鈫?POST /chat/action
    鈹?   Headers: X-Device-Id, Content-Type
    鈹?   Body: {message, images, enable_tools, timestamp}
    鈹?    鈻?瀹㈡埛绔悗绔?proxy.py 鈫?ServerProxy
    鈹?   鏂矾鍣ㄦ鏌?鈫?杩滅▼鍙敤?
    鈹?    鈹溾攢鈹€ Yes 鈫?杞彂鍒版湇鍔″櫒 xx.xx.xx.xx:9000/chat/action
    鈹?        鈹?    鈹?        鈻?    鈹?   鏈嶅姟鍣?chat/router.py
    鈹?        鈹溾攢鈹€ 鏋勫缓娑堟伅锛堜笂涓嬫枃鍘嬬缉 + 璁板繂娉ㄥ叆锛?    鈹?        鈹溾攢鈹€ LLM 娴佸紡璋冪敤锛坈hat_stream锛?    鈹?        鈹溾攢鈹€ 鎬濊€冭繃绋嬭В鏋愶紙StreamThinkParser锛?    鈹?        鈹溾攢鈹€ 宸ュ叿璋冪敤寰幆锛坈hat_with_tools锛?    鈹?        鈹?   鈹斺攢鈹€ MCP 宸ュ叿 鈫?WebSocket 鈫?瀹㈡埛绔墽琛?    鈹?        鈹斺攢鈹€ SSE 娴佸紡杩斿洖
    鈹?    鈹斺攢鈹€ No 鈫?鏈湴 fallback
              鈹溾攢鈹€ _local_chat_action_fallback
              鈹溾攢鈹€ LM Studio 127.0.0.1:12345
              鈹溾攢鈹€ Qwen3 VL 4B, ctx=128000, Q8_0
              鈹斺攢鈹€ SSE 娴佸紡杩斿洖锛堥甯х珛鍗冲彂閫?status锛?    鈹?    鈻?chat.js 鎺ユ敹 SSE 浜嬩欢
    鈹溾攢鈹€ thinking_chunk 鈫?杩囩▼鍖猴紙鎶樺彔锛?    鈹溾攢鈹€ reply_chunk 鈫?鍥炲鍖?    鈹溾攢鈹€ tool_call 鈫?宸ュ叿璋冪敤灞曠ず
    鈹溾攢鈹€ tool_result 鈫?宸ュ叿缁撴灉
    鈹溾攢鈹€ status 鈫?鐏拌壊灏忓瓧鎻愮ず
    鈹斺攢鈹€ done 鈫?瀹屾垚
```

### 41.2 璇煶瀵硅瘽鏁版嵁娴?
```
鐢ㄦ埛璇磋瘽
    鈹?    鈻?WakeWordDetector (鏈湴 VAD + Whisper)
    鈹?   妫€娴嬪埌 "Crowl"
    鈹?    鈻?CommandRecorder (VAD 鑷姩鎺у埗褰曢煶)
    鈹?   褰曢煶瀹屾垚
    鈹?    鈻?涓婁紶闊抽 鈫?鏈嶅姟鍣?/voice/chat
    鈹?    鈻?鏈嶅姟鍣?STT (faster-whisper) 鈫?鏂囨湰
    鈹?    鈻?鏈嶅姟鍣?LLM 鈫?鍥炲鏂囨湰
    鈹?    鈻?鏈嶅姟鍣?TTS (ChatTTS) 鈫?闊抽 base64
    鈹?    鈻?杩斿洖 {user_text, reply_text, thinking, audio_base64}
    鈹?    鈻?鍓嶇鎾斁闊抽 + 鏄剧ず鏂囨湰
```

### 41.3 宸ュ叿璋冪敤鏁版嵁娴?
```
LLM 鍐冲畾璋冪敤宸ュ叿
    鈹?    鈻?鏈嶅姟鍣?mcp_proxy/router.py
    鈹?   鏋勯€?JSON-RPC 娑堟伅
    鈹?   HMAC 绛惧悕
    鈹?    鈻?WebSocket 鈫?瀹㈡埛绔?mcp_ws_client.py
    鈹?   楠岃瘉绛惧悕 + 鏃堕棿鎴?    鈹?    鈻?desktop_action_server.py (瀛愯繘绋?
    鈹?   鎵ц宸ュ叿
    鈹?    鈻?杩斿洖缁撴灉 鈫?WebSocket 鈫?鏈嶅姟鍣?    鈹?    鈻?鏈嶅姟鍣ㄥ皢缁撴灉鍔犲叆 messages 鈫?缁х画瀵硅瘽
```

### 41.4 UI-TARS 鏁版嵁娴?
```
鐢ㄦ埛鎸囦护锛堝"鎵撳紑娴忚鍣?锛?    鈹?    鈻?瀹㈡埛绔埅鍥?鈫?POST /hybrid/ui_tars_infer
    鈹?   {screenshot: base64, instruction: "..."}
    鈹?    鈻?鏈嶅姟鍣?model_manager.switch_to_model("ui-tars-7b")
    鈹?    鈻?LM Studio 瑙嗚鎺ㄧ悊 鈫?raw_output
    鈹?   {Thought: "...", Action: "click(500, 300)"}
    鈹?    鈻?model_manager.restore_default_model()
    鈹?    鈻?杩斿洖 raw_output 鈫?瀹㈡埛绔В鏋?Action 鈫?鎵ц閿紶鎿嶄綔
    鈹?    鈻?寰幆锛堟埅鍥?鈫?鎺ㄧ悊 鈫?鎵ц锛夌洿鍒?finished()
```

---

## 42. 閮ㄧ讲鏋舵瀯

### 42.1 瀹㈡埛绔儴缃诧紙Windows锛?
**鍚姩娴佺▼**锛?
```
DesktopPetLauncher.exe (C++ Win32)
    鈹?    鈹溾攢鈹€ 1. 鏄剧ず杩涘害绐楀彛锛堝師鐢?Win32 杩涘害鏉★級
    鈹?    鈹溾攢鈹€ 2. 鍚姩 Python 鍚庣锛坲vicorn 8001锛?    鈹?   鈹斺攢鈹€ CREATE_NO_WINDOW 闅愯棌鎺у埗鍙?    鈹?    鈹溾攢鈹€ 3. 鍚姩 Electron 涓昏繘绋?    鈹?   鈹斺攢鈹€ main.js
    鈹?    鈹溾攢鈹€ 4. 鍚姩 UE5锛堝彲閫夛紝楂樹繚鐪熸ā寮忥級
    鈹?   鈹斺攢鈹€ DesktopPet.exe
    鈹?    鈹斺攢鈹€ 5. 鍒涘缓绯荤粺鎵樼洏
         鈹斺攢鈹€ 鍙抽敭鑿滃崟锛氭樉绀?闅愯棌/璁剧疆/閫€鍑?```

**杩涚▼娓呭崟**锛?
| 杩涚▼ | 璇存槑 | 绔彛 |
|------|------|------|
| DesktopPetLauncher.exe | C++ 鍚姩鍣?| 鈥?|
| python.exe | 鍚庣 FastAPI | 8001 |
| electron.exe | Electron 涓昏繘绋?| 鈥?|
| DesktopPet.exe | UE5 娓叉煋锛堝彲閫夛級 | 8765 (WS) |
| LM Studio | 鏈湴 LLM fallback | 12345 |

### 42.2 鏈嶅姟鍣ㄩ儴缃诧紙Linux锛?
**鏈嶅姟鍣?*锛歚xx.xx.xx.xx:9000`

**鏈嶅姟娓呭崟**锛?
| 鏈嶅姟 | 绔彛 | 璇存槑 |
|------|------|------|
| FastAPI 涓绘湇鍔?| 9000 | 17 璺敱妯″潡 |
| LM Studio | 1234 | qwen3.6@iq4_xs |
| SearXNG | 8888 | 鍏冩悳绱?|
| PostgreSQL | 5432 | 7 寮犺〃 |
| ChromaDB | 鈥?| 宓屽叆寮?|
| OpenClaw Gateway | 18789 | 澶氭笭閬撶綉鍏?|
| SENTINEL MCP | 8003 | OSINT 宸ュ叿 |
| Writer LLM | 8005 | qwen3-32b GPU |
| Supervisor LLM | 8006 | qwen3-14b CPU |
| Worker LLM | 8007 | qwen3-8b CPU |
| VL LLM | 8008 | qwen3-vl-8b GPU |
| CompreFace Mock | 3300 | 浜鸿劯璇嗗埆 |
| CLIP Service | 8101 | 鍥炬枃宓屽叆 |
| Whisper Service | 8100 | 闊抽杞綍 |
| dump-hub Mock | 8001 | 娉勯湶搴撴煡璇?|
| Leaky Mock | 8002 | stealer logs |
| Redis | 6379 | GPU 閿?+ 閫熺巼闄愬埗 |
| Neo4j | 7687 | 瀹炰綋鍥捐氨 |
| Milvus | 19530 | 浜鸿劯鍚戦噺 |
| Elasticsearch | 9200 | 娉勯湶鏁版嵁 |
| MongoDB | 27017 | stealer logs |

### 42.3 SSH 骞跺彂閮ㄧ讲

```python
# 16 骞跺彂 SSH 绠￠亾涓婁紶
DEPLOY_CONCURRENT = 16

async def deploy_to_server(local_path, remote_path):
    """骞跺彂 SSH 涓婁紶"""
    files = list(Path(local_path).rglob("*"))
    sem = asyncio.Semaphore(DEPLOY_CONCURRENT)

    async def upload(file):
        async with sem:
            # scp -P 22 file root@xx.xx.xx.xx:remote_path
            ...

    await asyncio.gather(*[upload(f) for f in files])
```

### 42.4 鏈嶅姟鍣ㄤ唬鐮佸浠?
鏈嶅姟鍣ㄤ唬鐮佸湪鏈湴椤圭洰鏍圭洰褰曠殑 `server/` 鏂囦欢澶逛腑澶囦唤锛?
```
pet_ai/
鈹溾攢鈹€ legacy/          # 瀹㈡埛绔唬鐮?鈹溾攢鈹€ server/          # 鏈嶅姟鍣ㄤ唬鐮佸浠?鈹?  鈹斺攢鈹€ backend/
鈹?      鈹溾攢鈹€ main.py
鈹?      鈹溾攢鈹€ config.py
鈹?      鈹溾攢鈹€ model_manager.py
鈹?      鈹溾攢鈹€ chat/
鈹?      鈹溾攢鈹€ llm/
鈹?      鈹溾攢鈹€ mcp_proxy/
鈹?      鈹溾攢鈹€ memory/
鈹?      鈹溾攢鈹€ search/
鈹?      鈹溾攢鈹€ tasks/
鈹?      鈹溾攢鈹€ storage/
鈹?      鈹溾攢鈹€ sentinel/
鈹?      鈹溾攢鈹€ langgraph/
鈹?      鈹溾攢鈹€ hybrid/
鈹?      鈹溾攢鈹€ visualization/
鈹?      鈹溾攢鈹€ cloud_drive/
鈹?      鈹溾攢鈹€ auth/
鈹?      鈹溾攢鈹€ stt/
鈹?      鈹溾攢鈹€ tts/
鈹?      鈹斺攢鈹€ openclaw/
鈹斺攢鈹€ 浠ｇ爜淇敼鏃ュ織/     # 姣忔淇敼鐨勮缁嗘棩蹇?```

---

## 43. 鍏抽敭鎶€鏈喅绛?
### 43.1 涓轰粈涔堥€夋嫨 LM Studio 鑰岄潪 vLLM/Ollama锛?
- **LM Studio** 鎻愪緵 OpenAI 鍏煎 API锛屾棤闇€棰濆寮€鍙戦€傞厤灞?- 鏀寔 `extra_body` 鍙傛暟浼犻€?`chat_template_kwargs`锛坬wen3.6 thinking 鎺у埗锛?- TTL 璁剧疆闃叉绌洪棽鍗歌浇锛? 澶╋級
- KV cache 閲忓寲閫夐」锛圦8_0/Q4_0/f16/f32锛?- 妯″瀷鍒囨崲 API 鏀寔 UI-TARS 娣峰悎鏋舵瀯

### 43.2 涓轰粈涔堜娇鐢?CLI 瀛愯繘绋嬭€岄潪 HTTP 璋冪敤 OpenClaw锛?
- OpenClaw 鍩轰簬 WebSocket Gateway锛孒TTP `/v1/chat/completions` 涓嶅伐浣?- CLI 瀛愯繘绋嬫洿鍙潬锛屾敮鎸?`--json` 缁撴瀯鍖栬緭鍑?- 鐜鍙橀噺娉ㄥ叆 token锛屾棤闇€纭紪鐮?- Windows 涓?`CREATE_NO_WINDOW` 闅愯棌鎺у埗鍙?
### 43.3 涓轰粈涔堝鎴风浣跨敤 ChromaDB 鑰岄潪 Pinecone/Weaviate锛?
- ChromaDB 宓屽叆寮忚繍琛岋紝鏃犻渶棰濆鏈嶅姟
- 鏀寔 PersistentClient 鎸佷箙鍖?- 涓?BAAI/bge-m3 瀹岀編闆嗘垚
- 瀹㈡埛绔?鏈嶅姟鍣ㄥ叡浜悓涓€鍚戦噺瀛樺偍鏍煎紡

### 43.4 涓轰粈涔堜娇鐢?HMAC 绛惧悕鑰岄潪 JWT锛?
- MCP WebSocket 閫氫俊鏄湰鍦?灞€鍩熺綉锛屾棤闇€ OAuth 娴佺▼
- HMAC-SHA256 鏇磋交閲?- 鏃堕棿鎴?+ nonce 闃查噸鏀炬敾鍑?- `hmac.compare_digest` 甯搁噺鏃堕棿姣旇緝闃叉椂搴忔敾鍑?
### 43.5 涓轰粈涔堜娇鐢?SSE 鑰岄潪 WebSocket 杩涜娴佸紡瀵硅瘽锛?
- SSE 鏄崟鍚戯紙鏈嶅姟鍣ㄢ啋瀹㈡埛绔級锛岃冻澶熷璇濆満鏅?- 鑷姩閲嶈繛鏈哄埗锛堟祻瑙堝櫒鍘熺敓鏀寔锛?- 鏇寸畝鍗曠殑閿欒澶勭悊
- HTTP/2 鍏煎鎬ф洿濂?
### 43.6 涓轰粈涔堜娇鐢?5 鍒嗛挓寮哄埗鏈湴妯″紡锛?
- 杩滅▼鏈嶅姟鍣ㄤ笉鍙揪鏃讹紝閬垮厤姣忔璇锋眰閮藉皾璇曡繙绋嬭繛鎺ワ紙5s 瓒呮椂锛?- 5 鍒嗛挓骞宠　浜嗘仮澶嶉€熷害鍜岀敤鎴蜂綋楠?- 瓒呮椂鍚庤嚜鍔ㄥ皾璇曡繙绋嬶紝鎴愬姛鍒欐仮澶嶆甯?
### 43.7 涓轰粈涔堥檺鍒跺巻鍙蹭负 10 杞紵

- 鏈湴灏忔ā鍨嬶紙Qwen3 VL 4B锛変笂涓嬫枃绐楀彛鏈夐檺
- 鍘嗗彶杩囬暱瀵艰嚧棣?token 寤惰繜婵€澧?- 10 杞紙20 鏉℃秷鎭級瑕嗙洊澶у鏁板璇濆満鏅?- 鏈嶅姟鍣ㄧ鏈夊畬鏁寸殑涓婁笅鏂囧帇缂╂満鍒讹紙鍒嗙骇鍘嬬缉锛?
---

## 44. 宸茬煡闄愬埗涓庡緟浼樺寲椤?
### 44.1 宸茬煡闄愬埗

| 闄愬埗 | 褰卞搷 | 缂撹В鎺柦 |
|------|------|---------|
| LM Studio `parallel=1` | 涓诲璇濅笌瀹氭椂浠诲姟涓嶅彲骞跺彂 | `chat_activity` slot 鍗忚皟 |
| 鍗?GPU锛圧TX 4080S 16GB锛?| writer/vl 妯″瀷涓嶅彲鍚屾椂鍔犺浇 | Redis 鍒嗗竷寮?GPU 浜掓枼閿?|
| 鏈湴 fallback 妯″瀷杈冨皬锛?B锛?| 杩滅▼涓嶅彲鐢ㄦ椂鍥炲璐ㄩ噺涓嬮檷 | 5 鍒嗛挓寮哄埗鏈湴妯″紡 |
| ChromaDB 涓嶆敮鎸佸垎甯冨紡 | 瀹㈡埛绔?鏈嶅姟鍣ㄩ渶鍚屾 | `/memory/sync` 绔偣 |
| OpenClaw 鍗曞苟鍙?| 涓庢闈㈠疇鐗╁叡浜ā鍨?| 鎺掗槦鏈哄埗 |
| 鏃ュ織鏂囦欢 Windows 閿佸畾 | 杞浆鍙兘澶辫触 | try/except 瀹归敊 |
| UE5 闇€瑕佺嫭绔嬬紪璇?| 閮ㄧ讲澶嶆潅搴﹂珮 | Three.js 浣滀负榛樿鍚庣 |

### 44.2 寰呬紭鍖栭」

1. **娴佸紡 TTS**锛氬綋鍓?ChatTTS 闈炴祦寮忓悎鎴愶紝鍙€冭檻娴佸紡浠ラ檷浣庨闊冲欢杩?2. **璁板繂鍘婚噸**锛氬綋鍓嶈蹇嗘彁鍙栧彲鑳戒骇鐢熼噸澶嶏紝闇€瑕佹洿濂界殑鍘婚噸绛栫暐
3. **涓婁笅鏂囧帇缂╃簿搴?*锛歵oken 浼扮畻鍩轰簬瀛楃鏁?4锛屽彲寮曞叆绮剧‘ tokenizer
4. **GPU 鍒╃敤鐜?*锛歋ENTINEL 鐨?GPU 浜掓枼閿佸彲浼樺寲涓洪槦鍒楄皟搴?5. **WebSocket 閲嶈繛**锛歁CP WebSocket 鏂嚎鍚庨噸杩炵瓥鐣ュ彲鏇存櫤鑳?6. **澶氳澶囧悓姝?*锛氬綋鍓嶅崟璁惧锛屽彲鎵╁睍澶氳澶囩姸鎬佸悓姝?7. **绂荤嚎妯″紡**锛氭湰鍦?fallback 妯″紡鍔熻兘鍙楅檺锛屽彲澧炲己绂荤嚎鑳藉姏

---

## 45. 蹇€熷弬鑰?
### 45.1 绔彛鍒嗛厤鎬昏

**瀹㈡埛绔紙Windows锛?*锛?
| 绔彛 | 鏈嶅姟 |
|------|------|
| 8001 | 瀹㈡埛绔悗绔?FastAPI |
| 12345 | 鏈湴 LM Studio锛坒allback锛?|
| 8765 | UE5 WebSocket |
| 18789 | OpenClaw Gateway |

**鏈嶅姟鍣紙Linux锛?*锛?
| 绔彛 | 鏈嶅姟 |
|------|------|
| 9000 | FastAPI 涓绘湇鍔?|
| 1234 | LM Studio |
| 8888 | SearXNG |
| 5432 | PostgreSQL |
| 6379 | Redis |
| 8003 | SENTINEL MCP Tool Server |
| 8005 | Writer LLM (32B GPU) |
| 8006 | Supervisor LLM (14B CPU) |
| 8007 | Worker LLM (8B CPU) |
| 8008 | VL LLM (VL-8B GPU) |
| 8100 | Whisper Service |
| 8101 | CLIP Service |
| 3300 | CompreFace Mock |
| 8001 | dump-hub Mock |
| 8002 | Leaky Mock |
| 7687 | Neo4j |
| 19530 | Milvus |
| 9200 | Elasticsearch |
| 27017 | MongoDB |

### 45.2 鍏抽敭閰嶇疆蹇€熷弬鑰?
```python
# 瀹㈡埛绔?LMSTUDIO_BASE_URL = "http://127.0.0.1:12345/v1"     # 鏈湴 fallback
LMSTUDIO_MODEL = "Qwen3 VL 4B"                       # 鏈湴妯″瀷
LMSTUDIO_CONTEXT_WINDOW = 128000                      # 鏈湴涓婁笅鏂?LMSTUDIO_KV_CACHE_QUANTIZATION = "Q8_0"               # KV 閲忓寲
MAX_HISTORY_TURNS = 10                                # 鍘嗗彶鎴柇
FORCE_LOCAL_DURATION = 300                            # 5 鍒嗛挓寮哄埗鏈湴

# 鏈嶅姟鍣?LMSTUDIO_MODEL = "qwen3.6@iq4_xs"                    # 涓绘ā鍨?LMSTUDIO_CONTEXT_LENGTH = 262144                      # 256K 涓婁笅鏂?LMSTUDIO_TTL = 6048800                               # 7 澶?TTL
LMSTUDIO_PARALLEL = 1                                 # 鍗?slot
LLM_MAX_TOKENS = 32768                               # 闃叉埅鏂?SEARCH_ASSISTANT_MODEL = None                         # 澶嶇敤涓绘ā鍨?LLAMA_SERVER_MAX_COUNT = 1                            # 鏈€澶у苟鍙?```

### 45.3 鏂囦欢璺緞蹇€熷弬鑰?
**瀹㈡埛绔叧閿矾寰?*锛堢浉瀵?`legacy/`锛夛細

| 璺緞 | 璇存槑 |
|------|------|
| `backend/main.py` | 鍚庣涓诲叆鍙?|
| `backend/config.py` | 閰嶇疆 |
| `backend/proxy.py` | ServerProxy |
| `backend/llm/ollama_client.py` | LLM 瀹㈡埛绔?|
| `backend/mcp/desktop_action_server.py` | MCP 宸ュ叿鏈嶅姟鍣?|
| `backend/data/chat_history.json` | 瀵硅瘽鍘嗗彶 |
| `backend/data/logs/` | 鏃ュ織鐩綍 |
| `backend/data/chromadb/` | ChromaDB 鍚戦噺瀛樺偍 |
| `assets/click_button.ogg` | 鎸夐挳闊虫晥 |
| `IDENTITY.md` | 绯荤粺鎻愮ず璇?|
| `NOTES.md` | 鎶€鑳借皟鐢ㄨ鍒?|

**鏈嶅姟鍣ㄥ叧閿矾寰?*锛堢浉瀵?`server/backend/`锛夛細

| 璺緞 | 璇存槑 |
|------|------|
| `main.py` | 涓诲叆鍙?|
| `config.py` | 閰嶇疆 |
| `model_manager.py` | LM Studio 绠＄悊 |
| `chat/router.py` | 瀵硅瘽璺敱 |
| `llm/client.py` | LLM 瀹㈡埛绔?|
| `mcp_proxy/router.py` | MCP 浠ｇ悊 |
| `storage/schema.sql` | 鏁版嵁搴撹〃瀹氫箟 |
| `storage/postgres.py` | PostgreSQL 杩炴帴姹?|
| `data/prompts/IDENTITY.md` | 鏈嶅姟鍣ㄧ绯荤粺鎻愮ず璇?|

### 45.4 甯哥敤 API 绔偣

**瀹㈡埛绔?*锛坄127.0.0.1:8001`锛夛細

| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/chat/action` | POST | 瀵硅瘽锛圫SE锛?|
| `/chat/history` | GET | 鍘嗗彶 |
| `/safety/status` | GET | 瀹夊叏鐘舵€?|
| `/monitor/system` | GET | 绯荤粺鐩戞帶 |
| `/ws/mcp` | WS | MCP WebSocket |

**鏈嶅姟鍣?*锛坄xx.xx.xx.xx:9000`锛夛細

| 绔偣 | 鏂规硶 | 璇存槑 |
|------|------|------|
| `/chat/action` | POST | 瀵硅瘽锛圫SE锛?|
| `/memory/search` | POST | 璁板繂妫€绱?|
| `/search/deep` | POST | 娣卞害鎼滅储 |
| `/tasks/create` | POST | 鍒涘缓浠诲姟 |
| `/hybrid/ui_tars_infer` | POST | UI-TARS 鎺ㄧ悊 |
| `/visualization/events` | GET | SSE 浜嬩欢娴?|
| `/cloud_drive/upload/{name}` | POST | 涓婁紶鏂囦欢 |

---

## 46. 闄勫綍

### 46.1 渚濊禆娓呭崟

**瀹㈡埛绔?Python 渚濊禆**锛?
| 鍖?| 鐢ㄩ€?|
|----|------|
| `fastapi` | Web 妗嗘灦 |
| `uvicorn` | ASGI 鏈嶅姟鍣?|
| `openai` | LM Studio API 瀹㈡埛绔?|
| `httpx` | HTTP 瀹㈡埛绔?|
| `websockets` | WebSocket 瀹㈡埛绔?|
| `sounddevice` | 闊抽 IO |
| `soundfile` | 闊抽鏂囦欢璇诲啓 |
| `numpy` | 鏁板€艰绠?|
| `webrtcvad` | 璇煶娲诲姩妫€娴?|
| `faster-whisper` | 璇煶璇嗗埆 |
| `ChatTTS` | 璇煶鍚堟垚 |
| `torch` | PyTorch锛圕hatTTS 渚濊禆锛?|
| `torchaudio` | 闊抽澶勭悊 |
| `chromadb` | 鍚戦噺鏁版嵁搴?|
| `FlagEmbedding` | BGE-M3 宓屽叆妯″瀷 |
| `psutil` | 绯荤粺鐩戞帶 |
| `pynvml` | GPU 鐩戞帶 |
| `pydantic` | 鏁版嵁楠岃瘉 |

**鏈嶅姟鍣?Python 渚濊禆**锛?
| 鍖?| 鐢ㄩ€?|
|------|------|
| `fastapi` + `uvicorn` | Web 妗嗘灦 |
| `openai` | LM Studio API锛?=1.12.0锛?|
| `asyncpg` | PostgreSQL 寮傛椹卞姩 |
| `httpx` | HTTP 瀹㈡埛绔?|
| `chromadb` | 鍚戦噺鏁版嵁搴?|
| `FlagEmbedding` | BGE-M3 宓屽叆 |
| `faster-whisper` | 璇煶璇嗗埆 |
| `ChatTTS` | 璇煶鍚堟垚 |
| `langgraph` | ReAct Agent |
| `langgraph-checkpoint-sqlite` | 妫€鏌ョ偣鎸佷箙鍖?|
| `playwright` | 娴忚鍣ㄨ嚜鍔ㄥ寲 |
| `face_recognition` | 浜鸿劯璇嗗埆锛圕ompreFace Mock锛?|
| `motor` / `pymongo` | MongoDB 椹卞姩 |
| `elasticsearch` | ES 瀹㈡埛绔?|
| `redis` | Redis 瀹㈡埛绔?|
| `neo4j` | Neo4j 椹卞姩 |
| `pymilvus` | Milvus 瀹㈡埛绔?|
| `rapidfuzz` | 妯＄硦瀛楃涓插尮閰?|
| `transformers` | CLIP 妯″瀷 |
| `Pillow` | 鍥惧儚澶勭悊 |
| `zstd` | 鍘嬬缉锛圕LI 璋冪敤锛?|

### 46.2 鐜鍙橀噺

**瀹㈡埛绔?*锛?
| 鍙橀噺 | 榛樿鍊?| 璇存槑 |
|------|--------|------|
| `HF_ENDPOINT` | `https://hf-mirror.com` | HuggingFace 闀滃儚 |
| `HF_HUB_DISABLE_TELEMETRY` | `1` | 绂佺敤閬ユ祴 |

**鏈嶅姟鍣?*锛?
| 鍙橀噺 | 榛樿鍊?| 璇存槑 |
|------|--------|------|
| `OPENCLAW_STATE_DIR` | 鈥?| OpenClaw 鐘舵€佺洰褰?|
| `OPENCLAW_HOME` | 鈥?| OpenClaw 涓荤洰褰?|
| `OPENCLAW_CONFIG_PATH` | 鈥?| OpenClaw 閰嶇疆璺緞 |
| `OPENCLAW_GATEWAY_TOKEN` | 鈥?| Gateway 璁よ瘉 token |
| `COMPREFACE_API_KEY` | 鈥?| CompreFace API Key |
| `CLIP_MODEL_PATH` | `openai/clip-vit-large-patch14` | CLIP 妯″瀷璺緞 |
| `ELASTICSEARCH_URL` | `http://localhost:9200` | ES 鍦板潃 |
| `MONGO_URL` | `mongodb://localhost:27017` | MongoDB 鍦板潃 |

### 46.3 浠ｇ爜淇敼鏃ュ織

姣忔浠ｇ爜淇敼閮藉湪 `浠ｇ爜淇敼鏃ュ織/` 鐩綍涓繚瀛?`.md` 鏂囦欢锛?
- 鏂囦欢鍚嶏細`YYYY-MM-DD-HH-MM-SS.md`
- 鍐呭锛氳缁嗘弿杩颁慨鏀逛簡浠€涔堛€佷负浠€涔堜慨鏀广€佸奖鍝嶈寖鍥?
### 46.4 寮€婧愪俊鎭?
| 椤?| 鍊?|
|----|-----|
| 浠撳簱鍚?| `wzb_crowl` |
| GitHub | `weiziboweizibo/wzb_crowl` |
| 璁稿彲璇?| GPL-3.0 |
| 鎻忚堪 | Crowl 鏄竴鍙綇鍦ㄤ綘 Windows 妗岄潰涓婄殑 3D 瀹犵墿 AI |

**寮€婧愯寖鍥?*锛氫粎 `github/` 鏂囦欢澶逛腑鐨勬枃浠?
**鏁忔劅淇℃伅澶勭悊**锛?- 瀵嗙爜 鈫?`password`
- IP 鈫?`XXX.XX.XX.XX`
- 鐢ㄦ埛鍚嶈矾寰?鈫?閫氱敤璺緞
- `IDENTITY.md` 鈫?绌虹櫧鏂囦欢

### 46.5 鏂囨。鐗堟湰鍘嗗彶

| 鐗堟湰 | 鏃ユ湡 | 璇存槑 |
|------|------|------|
| v1.0 | 2026-07-15 | 鍒濆鐗堟湰 |
| v2.0 | 2026-07-25 | 娣诲姞鏈嶅姟鍣ㄧ鏋舵瀯 |
| v3.0 | 2026-07-30 | 鍏ㄩ噺閲嶅啓锛?000+ 琛岋紝46 鑺傚畬鏁磋鐩?|

---

> **鏂囨。缁撴潫**
>
> 鏈枃妗ｅ熀浜庢簮鐮侀€愯鍒嗘瀽缂栧啓锛屾兜鐩?Crowl 妗岄潰瀹犵墿 AI 鐨勫畬鏁存灦鏋勫疄鐜般€?> 鎵€鏈夎鏁般€佺鍙ｃ€侀厤缃弬鏁板潎閫氳繃鑴氭湰楠岃瘉鎴栨簮鐮佺‘璁ゃ€?>
> 缁存姢鑰咃細鍩轰簬婧愮爜鑷姩鐢熸垚
> 鏈€鍚庢洿鏂帮細2026-07-30