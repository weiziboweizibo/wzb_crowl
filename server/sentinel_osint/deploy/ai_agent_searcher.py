# -*- coding: utf-8 -*-
"""
SENTINEL-OSINT AI Agent 涓績鎼滅储寮曟搸锛?026-07-25 閲嶆瀯鐗堬級
========================================================

璁捐鐞嗗康锛?- 浠?AI Agent 涓轰腑蹇冿紝LLM 涓诲鎼滅储绛栫暐
- 灏嗘墍鏈夋悳绱㈠伐鍏?鏈嶅姟鎵撳寘涓烘ā鍨嬪彲璋冪敤鐨?tools锛圤penAI function 鏍煎紡锛?- 妯″瀷鍒嗘瀽鏌ヨ 鈫?鍒跺畾鎼滅储璁″垝 鈫?璋冪敤宸ュ叿 鈫?澶勭悊缁撴灉 鈫?鍒ゆ柇鏄惁鍏呭垎
- 涓嶅厖鍒嗘椂妯″瀷缁х画璋冪敤宸ュ叿缁х画鎼滅储锛堝惊鐜紭鍖栵級
- 妯″瀷澶勭悊鎼滅储鍒扮殑淇℃伅锛屾渶缁堢敓鎴愭悳绱㈡姤鍛?- 铻嶅叆 langgraph StateGraph + Checkpoint 瀹炵幇闀挎湡浣滀笟鍜岃嚜鎴戜紭鍖?- 瀵瑰紓甯镐腑鏂湁瀹屽杽鐨勫鐞嗭紝涓嶅奖鍝嶆暣涓郴缁熻繍琛?- 鍙傝€冧富椤圭洰鐨勪笂涓嬫枃鍒嗙骇鍘嬬缉鏈哄埗搴斿涓婁笅鏂囦笉瓒?
鏋舵瀯锛?    鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?    鈹? User Query (e.g. "璋冩煡榄忓瓙鍗氫釜浜轰俊鎭?)              鈹?    鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?                            鈻?    鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?    鈹? LangGraph StateGraph                                鈹?    鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹?鈹?    鈹? 鈹?planner 鈹傗啋 鈹?searcher 鈹傗啋 鈹?reviewer 鈹傗啋 鈹倃riter鈹?鈹?    鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹攢鈹€鈹€鈹€鈹€鈹? 鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹?鈹?    鈹?                    鈹?           鈹?                 鈹?    鈹?                    鈻?           鈻?                 鈹?    鈹?             鈹屸攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?           鈹?    鈹?             鈹? AI Agent Tool Loop     鈹?           鈹?    鈹?             鈹? (LLM calls tools)      鈹?           鈹?    鈹?             鈹? - web_search           鈹?           鈹?    鈹?             鈹? - darkweb_search       鈹?           鈹?    鈹?             鈹? - wayback_search       鈹?           鈹?    鈹?             鈹? - username_search      鈹?           鈹?    鈹?             鈹? - email_search         鈹?           鈹?    鈹?             鈹? - domain_search        鈹?           鈹?    鈹?             鈹? - image_search         鈹?           鈹?    鈹?             鈹? - leak_search          鈹?           鈹?    鈹?             鈹? - fetch_url            鈹?           鈹?    鈹?             鈹? - finish_search        鈹?           鈹?    鈹?             鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?           鈹?    鈹斺攢鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹€鈹?
宸ュ叿璋冪敤寰幆锛堝弬鑰冧富椤圭洰 deep_search锛夛細
- 妯″瀷閫氳繃 tool_calls 璋冪敤宸ュ叿
- 宸ュ叿缁撴灉鍥炰紶缁欐ā鍨?- 妯″瀷鍒ゆ柇鏄惁缁х画璋冪敤宸ュ叿鎴栫粨鏉熸悳绱?- 涓婁笅鏂囪秴闄愭椂鍚敤鍒嗙骇鍘嬬缉锛圠1: tool 鎽樿 / L2: 鍒犻櫎鎬濊€冿級

寮傚父澶勭悊锛?- 鍗曚釜宸ュ叿澶辫触涓嶅奖鍝嶅叾浠栧伐鍏凤紙宸ュ叿绾у閿欙級
- LLM 璋冪敤澶辫触閲嶈瘯 2 娆★紙鎸囨暟閫€閬匡級
- 鏁翠釜 agent loop 瓒呮椂 1800s锛?0 鍒嗛挓锛?- Checkpoint 鎸佷箙鍖栬繘搴︼紝涓柇鍚庡彲鎭㈠

渚濊禆锛?- langgraph (StateGraph, MemorySaver, SqliteSaver)
- openai (LLM 瀹㈡埛绔?
- osint_tools (鎵€鏈?OSINT 宸ュ叿鍖呰鍣?
- llm_client (LLM 璋冪敤)
"""
from __future__ import annotations

import json
import logging
import os
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

# ============================================================================
# langgraph 瀵煎叆锛堟牳蹇冪紪鎺掓鏋讹級
# ============================================================================
try:
    from langgraph.graph import StateGraph, END
    from langgraph.checkpoint.memory import MemorySaver
    _HAS_LANGGRAPH = True
except ImportError:
    try:
        # 鍏煎鏃х増璺緞
        from langgraph.graph import StateGraph, END
        _HAS_LANGGRAPH = True
        MemorySaver = None  # type: ignore
    except ImportError:
        _HAS_LANGGRAPH = False
        StateGraph = None  # type: ignore
        END = None  # type: ignore
        MemorySaver = None  # type: ignore

# ============================================================================
# OpenAI SDK 瀵煎叆锛堢敤浜庡伐鍏疯皟鐢ㄥ惊鐜級
# ============================================================================
try:
    from openai import OpenAI
    _HAS_OPENAI = True
except ImportError:
    _HAS_OPENAI = False
    OpenAI = None  # type: ignore

# ============================================================================
# 寤惰繜瀵煎叆 config / llm_client / osint_tools
# ============================================================================
try:
    import config as _cfg
except ImportError:
    _cfg = None  # type: ignore

try:
    import llm_client as _llm
except ImportError:
    try:
        from agent import llm_client as _llm  # type: ignore
    except ImportError:
        _llm = None  # type: ignore

try:
    import osint_tools as _ot
except ImportError:
    try:
        from agent import osint_tools as _ot  # type: ignore
    except ImportError:
        _ot = None  # type: ignore

# ============================================================================
# 鏃ュ織閰嶇疆锛堟寜鐢ㄦ埛瑙勫垯锛氱粺涓€鏃ュ織杈撳嚭锛岃褰曞惎鍔?璋冪敤/鎶ラ敊锛?# ============================================================================
logger = logging.getLogger("sentinel.ai_agent_searcher")
logger.setLevel(logging.INFO)
if not logger.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("[%(asctime)s][%(name)s][%(levelname)s] %(message)s"))
    logger.addHandler(_h)

logger.info(
    "AI Agent 鎼滅储寮曟搸妯″潡鍔犺浇 (langgraph=%s, openai=%s, llm=%s, osint_tools=%s)",
    _HAS_LANGGRAPH, _HAS_OPENAI, _llm is not None, _ot is not None,
)


# ============================================================================
# 閰嶇疆甯搁噺
# ============================================================================
# LLM 閰嶇疆锛堝鐢ㄤ富 LLM Server锛?_LLM_SERVER_URL = os.getenv("SENTINEL_LLM_SERVER_URL", "http://127.0.0.1:1234")
_LLM_API_KEY = os.getenv("SENTINEL_LLM_API_KEY", "")
_LLM_MODEL = os.getenv("SENTINEL_LLM_MODEL_NAME", "qwythos-9b-claude-mythos-5-1m")

# Agent 寰幆闄愬埗锛?026-07-26 v4 澧炲己鎼滅储寮哄害鐗堬級
# 鐩爣锛氭渶澶у寲鎼滅储娣卞害鍜屽箍搴︼紝涓嶈€冭檻鎬ц兘娑堣€楀拰鎼滅储鏃堕棿
_MAX_TOOL_CALLS_PER_TURN = 30  # 鍗曡疆鏈€澶氳皟鐢?30 娆″伐鍏凤紙v4: 20鈫?0锛岃 LLM 鍗曡疆骞惰鏇村鏌ヨ锛?_MAX_SEARCH_TURNS = 100  # 鏈€澶?100 杞悳绱紙v4: 10鈫?00锛屾繁搴︽寲鎺橈級
_HARD_TOOL_LIMIT = 1000  # 纭檺鍒讹細1000 娆″伐鍏疯皟鐢ㄥ厹搴曪紙v4: 30鈫?000锛屽垹闄よ蒋闄愬埗锛?_AGENT_TIMEOUT = 14400  # 鏁翠釜 agent 瓒呮椂 4 灏忔椂锛坴4: 30鍒嗛挓鈫?灏忔椂锛?_LLM_TIMEOUT = 600  # 鍗曟 LLM 璋冪敤瓒呮椂 600s锛坴5: 300鈫?00锛宼hinking 妯″紡闇€瑕佹洿闀挎椂闂达級
_LLM_MAX_TOKENS = 16384  # LLM 鍗曟鏈€澶?token 鏁帮紙v5: 8192鈫?6384锛宼hinking 妯″紡闇€瑕佹洿澶氱┖闂达級
_MAX_TOKENS_WARNING = 15000  # 瓒呰繃姝ゅ€艰涓哄彲鑳借鎴柇锛坴5: 7200鈫?5000锛?
# 涓婁笅鏂囩鐞嗭紙v4: 256K 涓婁笅鏂囩獥鍙ｏ紝鍖归厤涓婚」鐩厤缃級
_CONTEXT_WINDOW = 262144  # 涓婁笅鏂囩獥鍙ｅぇ灏忥細32K 鈫?256K锛?62144 tokens锛?_COMPRESS_L1_THRESHOLD = 0.7  # 70% 闃堝€兼墠瑙﹀彂 L1 鍘嬬缉锛坴4: 10%鈫?0%锛?56K 涓婁笅鏂囪冻澶熷ぇ锛屽皯鍘嬬缉锛?_COMPRESS_L2_THRESHOLD = 0.85  # 85% 闃堝€兼墠瑙﹀彂 L2 鍘嬬缉锛坴4: 60%鈫?5%锛?

# ============================================================================
# 宸ュ叿瀹氫箟锛圤penAI function 鏍煎紡锛屼緵 LLM 璋冪敤锛?# ============================================================================

_WEB_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": (
            "閫氳繃 SearXNG + 鐩磋繛澶氭簮鎼滅储寮曟搸锛圔ing/Sogou/360锛夋煡璇簰鑱旂綉瀹炴椂淇℃伅锛堟槑缃戞悳绱級銆?
            "鏈伐鍏蜂細鑱氬悎澶氫釜鎼滅储寮曟搸鐨勭粨鏋滐紝鑷姩鍘婚噸銆佽繃婊や綆璐ㄩ噺鏉ユ簮銆佹寜鐩稿叧搴︽帓搴忋€?
            "\n\n"
            "### 鏌ヨ鍏抽敭璇嶅啓娉曪紙鍐冲畾鎼滅储鍑嗙‘鐜囩殑鍏抽敭锛?
            "\n"
            "涓嶈鐢ㄨ嚜鐒惰瑷€鍘熷彞鎼滅储锛佽鎶婇棶棰樻敼鍐欐垚鐭叧閿瘝锛歕n"
            '- 閿欒锛歲="榄忓瓙鍗氭墍鍦ㄧ殑瀛︽牎鐨勪俊鎭畼缃戝叕浼楀彿娲诲姩"\n'
            '- 姝ｇ‘锛歲="榄忓瓙鍗?瀛︽牎 瀹樼綉"\n'
            '- 姝ｇ‘锛歲="榄忓瓙鍗?鍏紬鍙?娲诲姩"\n'
            "\n"
            "鎼滅储鎶€宸э細\n"
            "- 鐢ㄤ笉鍚岀殑鍏抽敭璇嶅娆¤皟鐢紝浠庡瑙掑害鏀堕泦淇℃伅锛堟瘡娆℃崲涓嶅悓缁村害锛塡n"
            "- 蹇呰鏃朵娇鐢ㄨ嫳鏂囧叧閿瘝鎼滅储鍥介檯璧勬枡锛堝 iPhone 18 leak specs锛塡n"
            "- 浣跨敤 site: 璇硶闄愬畾鏉冨▉鏉ユ簮锛堝 site:edu.cn 榄忓瓙鍗氾級\n"
            "- 浣跨敤 filetype: 璇硶鎼滅储娉勯湶鏂囨。锛堝 filetype:pdf 榄忓瓙鍗氾級\n"
            "- 浣跨敤寮曞彿绮剧‘鍖归厤锛堝 \"榄忓瓙鍗歕" 浜戝崡璐㈢粡锛塡n"
            "- 浣跨敤 - 鎺掗櫎鍏抽敭璇嶏紙濡?榄忓瓙鍗?-鏇归瓘 -榄忓浗锛塡n"
            "- 鍙寚瀹?categories 缂╁皬鑼冨洿锛坓eneral/news/images/files/it/science/social media/videos锛塡n"
            "- 鍙寚瀹?language 闄愬畾缁撴灉璇█锛堜腑鏂囩敤 zh-CN锛岃嫳鏂囩敤 en锛塡n"
            "- 鍙寚瀹?time_range 闄愬畾鏃堕棿鑼冨洿锛坉ay/week/month/year锛塡n"
            "- 鍙炕椤碉紙pageno=2,3...锛夎幏鍙栨洿澶氱粨鏋淺n"
            "\n"
            "### 娣卞害鎼滅储绛栫暐锛坴4 澧炲己锛?
            "鏈伐鍏锋敮鎸佹繁搴︽悳绱㈡ā寮忥細褰?deep_search=true 鏃讹紝浼氳嚜鍔ㄧ敤澶氫釜鐩稿叧鍏抽敭璇嶅苟琛屾悳绱紝"
            "鑱氬悎鍘婚噸鍚庤繑鍥炴洿澶氱粨鏋滐紙閫傚悎涓€娆℃€ц幏鍙栨煇涓富棰樼殑鍏ㄩ潰淇℃伅锛夈€?
            "\n\n"
            "杩斿洖锛氭爣棰樸€乁RL銆佹憳瑕佺墖娈点€佹潵婧愬紩鎿庛€佺浉鍏冲害璇勫垎銆?
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "鎼滅储鍏抽敭璇嶏紙鐭叧閿瘝锛屼笉鏄嚜鐒惰瑷€鍘熷彞锛夈€傛敮鎸?site:銆乫iletype:銆佸紩鍙枫€? 鎺掗櫎绛夎娉曘€?,
                },
                "categories": {
                    "type": "string",
                    "description": "鎼滅储绫诲埆锛岄粯璁?general銆傚彲閫夛細general/news/images/files/it/science/social media/videos/maps",
                    "default": "general",
                },
                "max_results": {
                    "type": "integer",
                    "description": "杩斿洖缁撴灉鏈€澶ф潯鏁帮紙1-50锛夛紝榛樿 20锛坴4: 15鈫?0锛?,
                    "default": 20,
                },
                "pageno": {
                    "type": "integer",
                    "description": "椤电爜锛岄粯璁?1銆傜炕椤靛彲鑾峰彇鏇村缁撴灉",
                    "default": 1,
                },
                "language": {
                    "type": "string",
                    "description": "缁撴灉璇█锛岄粯璁?zh-CN銆傚彲閫夛細zh-CN锛堜腑鏂囷級銆乪n锛堣嫳鏂囷級銆乯a锛堟棩璇級绛?,
                    "default": "zh-CN",
                },
                "time_range": {
                    "type": "string",
                    "description": "鏃堕棿鑼冨洿杩囨护銆傚彲閫夛細day锛堝綋澶╋級銆亀eek锛堜竴鍛級銆乵onth锛堜竴鏈堬級銆亂ear锛堜竴骞达級銆傜暀绌鸿〃绀轰笉闄愭椂闂?,
                    "default": "",
                },
                "deep_search": {
                    "type": "boolean",
                    "description": "娣卞害鎼滅储妯″紡锛坴4鏂板锛夛細true=鑷姩澶氬叧閿瘝骞惰鎼滅储锛宖alse=鍗曟鎼滅储銆傞粯璁?false",
                    "default": False,
                },
            },
            "required": ["query"],
        },
    },
}

_DARKWEB_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "darkweb_search",
        "description": (
            "鏆楃綉缁煎悎鎼滅储锛坴5 澧炲己鐗堬細鑱氬悎鎵€鏈夋殫缃戙€庢槑缃戝奖瀛愩€忔簮锛屼笉鎺ュ叆 Tor锛夈€?
            "鎸夈€庢殫缃戞悳绱紭鍖?md銆忔柟妗堬紝骞跺彂鏌ヨ澶氫釜鏄庣綉鍙闂殑鏆楃綉鏁版嵁婧愶細\n"
            "- SearXNG onions 绫诲埆锛堟殫缃戝厓鎼滅储锛塡n"
            "- Ahmia.fi锛堟渶澶ф殫缃戞悳绱㈠紩鎿庯紝鏄庣綉鍙洿杈撅級\n"
            "- DarkSearch.io锛堟殫缃戞悳绱㈠紩鎿庯級\n"
            "- OnionTree锛堝紑婧?.onion 浠撳簱锛孭GP 绛惧悕鍙璁★級\n"
            "- ransomwatch锛堝嫆绱㈣蒋浠跺洟浼欑珯鐐圭洃鎺э級\n"
            "\n"
            "鐢ㄤ簬璋冩煡锛歕n"
            "- 娉勯湶鏁版嵁鍦ㄦ殫缃戠殑娴侀€氭儏鍐礬n"
            "- 榛戝璁哄潧璁ㄨ銆佸湴涓嬪競鍦轰俊鎭痋n"
            "- 鍕掔储杞欢鍥紮澹版槑鍜屽彈瀹宠€呭垪琛╘n"
            "- 宸茬煡 .onion 鏈嶅姟鐨勬儏鎶ュ疄浣揬n"
            "\n"
            "鎼滅储绛栫暐锛歕n"
            "- 鐢ㄨ嫳鏂囧叧閿瘝锛堟殫缃戝唴瀹瑰涓鸿嫳鏂囷級\n"
            "- 澶氭璋冪敤锛屾崲涓嶅悓瑙掑害鐨勫叧閿瘝\n"
            "- 璋冩煡浜哄悕鏃跺悓鏃舵悳绱㈤偖绠便€佺敤鎴峰悕鍙樹綋\n"
            "- 璋冩煡浜嬩欢鏃舵悳绱簨浠跺悕+leak/breach/sale绛夊叧閿瘝\n"
            "\n"
            "鍚堣杈圭晫锛氫粎鏌ヨ鏄庣綉鍙闂殑鏆楃綉鎶曞奖鏁版嵁锛屼笉鎺ュ叆 Tor2Web 缃戝叧銆?
            "\n"
            "杩斿洖锛氭殫缃戦〉闈?URL锛?onion锛夈€佹爣棰樸€佹憳瑕併€佹潵婧愬紩鎿庛€佸嫆绱㈠洟浼欏０鏄庣瓑銆?
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "鎼滅储鍏抽敭璇嶏紙寤鸿鐢ㄨ嫳鏂囷紝鏆楃綉鍐呭澶氫负鑻辨枃銆傚 'iPhone 18 leak'銆?wei zibo breach'锛?,
                },
                "max_results": {
                    "type": "integer",
                    "description": "杩斿洖缁撴灉鏈€澶ф潯鏁帮紝榛樿 50锛坴5: 15鈫?0锛屾墿澶ф悳绱㈣寖鍥达級",
                    "default": 50,
                },
            },
            "required": ["query"],
        },
    },
}

_WAYBACK_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "wayback_search",
        "description": (
            "Wayback Machine 鍘嗗彶蹇収鎼滅储銆傛煡璇㈢綉椤电殑鍘嗗彶瀛樻。锛?
            "鐢ㄤ簬鑾峰彇宸茶鍒犻櫎鐨勯〉闈㈠唴瀹广€佽拷婧俊鎭彉鍖栧巻鍙层€?
            "澶氭簮瀹归敊锛歛rchive.org + Memento + SearXNG 缂撳瓨銆?
            "\n"
            "浣跨敤鏃舵満锛歕n"
            "- 褰撳墠椤甸潰 404 鎴栬鍒犻櫎锛屼絾闇€瑕佸巻鍙插唴瀹筡n"
            "- 杩芥函鏌愪釜浜嬩欢鐨勬椂闂寸嚎\n"
            "- 楠岃瘉淇℃伅鏄惁琚鏀筡n"
            "\n"
            "杩斿洖锛氬巻鍙插揩鐓?URL銆佹椂闂存埑銆佸唴瀹规憳瑕併€?
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "鏌ヨ鍏抽敭璇嶆垨 URL",
                },
                "max_results": {
                    "type": "integer",
                    "description": "杩斿洖缁撴灉鏈€澶ф潯鏁帮紝榛樿 10",
                    "default": 10,
                },
            },
            "required": ["query"],
        },
    },
}

_USERNAME_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "username_search",
        "description": (
            "鐢ㄦ埛鍚嶆悳绱紙绀句氦璐﹀彿鏋氫妇锛夈€傞€氳繃 Maigret/Sherlock/Blackbird 绛夊伐鍏凤紝"
            "鍦?300+ 绀句氦骞冲彴涓婃悳绱㈡寚瀹氱敤鎴峰悕鐨勮处鍙枫€?
            "\n"
            "浣跨敤鏃舵満锛歕n"
            "- 璋冩煡鐩爣浣跨敤鏌愪釜鐢ㄦ埛鍚嶏紙濡?user_name銆亀zb2024锛塡n"
            "- 闇€瑕佸彂鐜扮洰鏍囧湪鍚勪釜骞冲彴鐨勭ぞ浜よ处鍙穃n"
            "\n"
            "杩斿洖锛氬悇骞冲彴璐﹀彿 URL銆佸ご鍍忋€佷釜浜虹畝浠嬨€佹渶杩戞椿鍔ㄣ€?
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "username": {
                    "type": "string",
                    "description": "瑕佹悳绱㈢殑鐢ㄦ埛鍚?,
                },
            },
            "required": ["username"],
        },
    },
}

_EMAIL_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "email_search",
        "description": (
            "閭鎼滅储锛堣处鍙峰綊灞?+ 娉勯湶鏌ヨ锛夈€傞€氳繃 Holehe 鏌ヨ閭娉ㄥ唽鐨勭綉绔欙紝"
            "閫氳繃 HIBP/IntelX/BreachDirectory 鏌ヨ閭娑夊強鐨勬硠闇蹭簨浠躲€?
            "\n"
            "浣跨敤鏃舵満锛歕n"
            "- 宸茬煡鐩爣閭锛堝 user@example.com锛塡n"
            "- 闇€瑕佹煡璇㈤偖绠辨敞鍐屼簡鍝簺缃戠珯\n"
            "- 闇€瑕佹煡璇㈤偖绠辨槸鍚﹀湪鏁版嵁娉勯湶浜嬩欢涓璡n"
            "\n"
            "杩斿洖锛氭敞鍐岀綉绔欏垪琛ㄣ€佹硠闇蹭簨浠跺垪琛ㄣ€佹硠闇叉暟鎹憳瑕併€?
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "email": {
                    "type": "string",
                    "description": "瑕佹煡璇㈢殑閭鍦板潃",
                },
            },
            "required": ["email"],
        },
    },
}

_DOMAIN_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "domain_search",
        "description": (
            "鍩熷悕/缃戠珯鎯呮姤鎼滅储銆傞€氳繃 theHarvester/SpiderFoot 绛夊伐鍏锋敹闆嗗煙鍚嶄俊鎭細\n"
            "- 瀛愬煙鍚嶆灇涓綷n"
            "- DNS 璁板綍\n"
            "- 閭璁板綍\n"
            "- 寮€鏀剧鍙n"
            "- 鎶€鏈爤\n"
            "\n"
            "浣跨敤鏃舵満锛歕n"
            "- 璋冩煡鐩爣鎷ユ湁/鍏宠仈鐨勭綉绔橽n"
            "- 闇€瑕佷簡瑙ｇ綉绔欑殑鎶€鏈灦鏋刓n"
            "- 鍙戠幇鐩爣鐨勫瓙鍩熷悕鍜屾湇鍔n"
            "\n"
            "杩斿洖锛氬瓙鍩熷悕鍒楄〃銆丏NS 璁板綍銆侀偖绠辫褰曘€佸紑鏀剧鍙ｃ€?
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "瑕佹煡璇㈢殑鍩熷悕锛堝 example.com锛?,
                },
            },
            "required": ["domain"],
        },
    },
}

_IMAGE_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "image_search",
        "description": (
            "鍥剧墖鎼滅储锛堝绫诲埆鑱氬悎锛夈€傞€氳繃 SearXNG images 绫诲埆鎼滅储鍥剧墖锛?
            "鐢ㄤ簬鑾峰彇鐩爣鐨勭収鐗囥€佹椿鍔ㄧ幇鍦哄浘銆佷骇鍝佸浘绛夈€?
            "\n"
            "浣跨敤鏃舵満锛歕n"
            "- 闇€瑕佽幏鍙栫洰鏍囩殑鐓х墖锛堜汉鍚?+ 鐓х墖锛塡n"
            "- 闇€瑕佽幏鍙栦骇鍝?浜嬩欢鐨勫浘鐗囪瘉鎹甛n"
            "- 闇€瑕佽幏鍙栨椿鍔ㄧ幇鍦哄浘\n"
            "\n"
            "杩斿洖锛氬浘鐗?URL銆佺缉鐣ュ浘銆佹潵婧愰〉闈€佸昂瀵搞€?
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "鍥剧墖鎼滅储鍏抽敭璇嶏紙濡?'榄忓瓙鍗?鐓х墖'銆?iPhone 18 娉勯湶鍥?锛?,
                },
                "max_results": {
                    "type": "integer",
                    "description": "杩斿洖缁撴灉鏈€澶ф潯鏁帮紝榛樿 20",
                    "default": 20,
                },
            },
            "required": ["query"],
        },
    },
}

_LEAK_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "leak_search",
        "description": (
            "鏁版嵁娉勯湶缁煎悎鏌ヨ锛坴5 澧炲己鐗堬細鑱氬悎鎵€鏈夊厤璐规硠闇插簱婧愶級銆?
            "鎸夈€庢殫缃戞悳绱紭鍖?md銆忔柟妗堬紝骞跺彂鏌ヨ澶氫釜鍏嶈垂娉勯湶搴擄細\n"
            "- HIBP (HaveIBeenPwned)锛氶偖绠?鎵嬫満鍙锋槸鍚﹀湪鐭ュ悕娉勯湶涓璡n"
            "- IntelX (IntelligenceX)锛氭硠闇插簱/鏆楃綉/褰掓。鎼滅储\n"
            "- BreachDirectory锛氬厤璐归偖绠辨硠闇叉煡璇n"
            "- DeHashed 鍏嶈垂妗ｏ細娉勯湶鏁版嵁鐗囨鏌ヨ\n"
            "- Hudson Rock锛氬厤璐?stealer logs 鏌ヨ\n"
            "- Snusbase 鍏嶈垂妗n"
            "- Leakedpassword.com锛氬厤璐瑰瘑鐮佹硠闇叉煡璇n"
            "- dump-hub锛堟湰鍦版墭绠★紝濡傚彲鐢級\n"
            "- Leaky锛堟湰鍦?stealer logs锛屽鍙敤锛塡n"
            "\n"
            "浣跨敤鏃舵満锛歕n"
            "- 璋冩煡鐩爣鏄惁鍦ㄥ叕寮€娉勯湶鏁版嵁搴撲腑\n"
            "- 闇€瑕佷簡瑙ｇ洰鏍囩殑涓汉淇℃伅娉勯湶鎯呭喌\n"
            "- 鏌ヨ閭/鐢ㄦ埛鍚?鐢佃瘽鐨勬硠闇茶褰昞n"
            "- 鏆楃綉娉勯湶鏁版嵁鏌ヨ\n"
            "\n"
            "鏌ヨ鎶€宸э細\n"
            "- 閭鏌ヨ锛氱洿鎺ヤ紶閭鍦板潃\n"
            "- 鐢ㄦ埛鍚嶆煡璇細浼犵敤鎴峰悕鍙樹綋锛堝 user_name銆亀eizibo2024锛塡n"
            "- 澶氭璋冪敤锛岃鐩栫洰鏍囩殑澶氫釜鏍囪瘑绗n"
            "\n"
            "杩斿洖锛氭硠闇蹭簨浠跺垪琛ㄣ€佹硠闇叉暟鎹瓧娈点€佹硠闇叉椂闂淬€佹潵婧愩€佸瘑鐮佸搱甯岀瓑銆?
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "鏌ヨ鍏抽敭璇嶏紙閭銆佺敤鎴峰悕銆佺數璇濈瓑锛屽 'user@example.com'銆?user_name'锛?,
                },
            },
            "required": ["query"],
        },
    },
}

_FETCH_URL_TOOL = {
    "type": "function",
    "function": {
        "name": "fetch_url",
        "description": (
            "鎵撳紑鎸囧畾缃戦〉骞舵彁鍙栨鏂囧唴瀹癸紝鐢ㄤ簬楠岃瘉鎼滅储鎽樿銆佽幏鍙栫簿纭暟鎹€?
            "\n\n"
            "浣跨敤鏃舵満锛歕n"
            "- 鏌愪釜鎼滅储缁撴灉鐨勬爣棰?鎽樿鐪嬭捣鏉ラ珮搴︾浉鍏筹紝闇€瑕佺‘璁ゆ鏂囩粏鑺俓n"
            "- 闇€瑕佽幏鍙栧叿浣撴暟鎹紙濮撳悕銆佸鏍°€佹棩鏈熴€佽鏍笺€佸弬鏁帮級\n"
            "- 闇€瑕佸垽鏂綉椤靛唴瀹规槸鍚︽潈濞併€佸噯纭€佹渶鏂癨n"
            "\n"
            "娉ㄦ剰锛歕n"
            "- 姣忔璋冪敤浼氭秷鑰楁椂闂达紝浼樺厛璇诲彇鏈€鐩稿叧銆佹渶鏉冨▉鐨?1-3 涓〉闈n"
            "- 杩斿洖鐨勬槸鎻愬彇鍚庣殑鏂囨湰锛屼笉鏄師濮?HTML\n"
            "- 濡傛灉缃戦〉鎵撳紑澶辫触锛屼細鍦ㄧ粨鏋滀腑璇存槑鍘熷洜"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "瑕佽鍙栫殑缃戦〉 URL",
                },
                "max_length": {
                    "type": "integer",
                    "description": "鏈€澶ц繑鍥炲瓧绗︽暟锛?00-12000锛夛紝榛樿 6000",
                    "default": 6000,
                },
            },
            "required": ["url"],
        },
    },
}

_FINISH_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "finish_search",
        "description": (
            "褰撳凡鏀堕泦鍒拌冻澶熷彲闈犱俊鎭椂璋冪敤姝ゅ伐鍏风粨鏉熸悳绱紝骞舵彁浜ゆ渶缁堟姤鍛娿€?
            "鎶ュ憡蹇呴』鏄彁鐐煎悗鐨勭簿纭俊鎭紝鑰屼笉鏄師濮嬬綉椤靛爢鐮屻€?
            "\n\n"
            "鎶ュ憡瑕佹眰锛歕n"
            "- 缁撴瀯鍖栬緭鍑猴紙鏍囬銆佹憳瑕併€佸叧閿彂鐜般€佹潵婧愰摼鎺ャ€佸彲淇″害璇勭骇锛塡n"
            "- 淇℃伅鍑嗙‘锛堟潵婧愬彲杩芥函锛塡n"
            "- 瑕嗙洊鍏ㄩ潰锛堝凡浠庡涓搴︽悳绱㈤獙璇侊級\n"
            "- 鏍囨敞涓嶇‘瀹氱殑淇℃伅锛堟湭缁忚瘉瀹烇級\n"
            "\n"
            "璋冪敤姝ゅ伐鍏峰悗锛屾悳绱㈡祦绋嬬粨鏉熴€?
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "report": {
                    "type": "string",
                    "description": "鏈€缁堟悳绱㈡姤鍛婏紙缁撴瀯鍖?Markdown 鏍煎紡锛?,
                },
                "confidence": {
                    "type": "number",
                    "description": "淇℃伅鍙俊搴﹁瘎绾?0.0-1.0锛?.0=瀹屽叏纭锛?.5=閮ㄥ垎纭锛?.0=鏈瘉瀹烇級",
                    "default": 0.7,
                },
                "coverage": {
                    "type": "string",
                    "description": "鎼滅储瑕嗙洊搴﹁瘎浼帮細宸叉悳绱㈢殑鍏抽敭缁村害锛堝 '浜哄悕+瀛︽牎+绀句氦璐﹀彿+娉勯湶鏁版嵁'锛?,
                },
            },
            "required": ["report"],
        },
    },
}

# 鎵€鏈夊伐鍏峰垪琛?ALL_TOOLS = [
    _WEB_SEARCH_TOOL,
    _DARKWEB_SEARCH_TOOL,
    _WAYBACK_SEARCH_TOOL,
    _USERNAME_SEARCH_TOOL,
    _EMAIL_SEARCH_TOOL,
    _DOMAIN_SEARCH_TOOL,
    _IMAGE_SEARCH_TOOL,
    _LEAK_SEARCH_TOOL,
    _FETCH_URL_TOOL,
    _FINISH_SEARCH_TOOL,
]

# 宸ュ叿鍚?鈫?鍑芥暟鏄犲皠
_TOOL_FUNCTIONS = {
    "web_search": "_tool_web_search",
    "darkweb_search": "_tool_darkweb_search",
    "wayback_search": "_tool_wayback_search",
    "username_search": "_tool_username_search",
    "email_search": "_tool_email_search",
    "domain_search": "_tool_domain_search",
    "image_search": "_tool_image_search",
    "leak_search": "_tool_leak_search",
    "fetch_url": "_tool_fetch_url",
    "finish_search": "_tool_finish_search",
}


# ============================================================================
# 宸ュ叿瀹炵幇锛堟瘡涓伐鍏疯繑鍥炵粨鏋勫寲 JSON 瀛楃涓诧級
# ============================================================================

def _truncate_result(data: Any, max_chars: int = 20000) -> str:
    """鎴柇宸ュ叿缁撴灉鍒版寚瀹氬瓧绗︽暟锛岄伩鍏嶄笂涓嬫枃鐖嗙偢銆?
    v4: max_chars 8000鈫?0000锛?56K 涓婁笅鏂囪冻澶熷绾虫洿澶氬師濮嬫暟鎹紝
    璁?LLM 鑳界湅鍒版洿瀹屾暣鐨勬悳绱㈢粨鏋滆繘琛屾繁搴﹀垎鏋愩€?    """
    s = json.dumps(data, ensure_ascii=False, default=str)
    if len(s) > max_chars:
        return s[:max_chars] + f"\n...[鎴柇锛屽師濮嬮暱搴?{len(s)} 瀛楃]"
    return s


def _tool_web_search(query: str, categories: str = "general", max_results: int = 20,
                     pageno: int = 1, language: str = "zh-CN",
                     time_range: str = "", deep_search: bool = False) -> str:
    """鏄庣綉鎼滅储宸ュ叿瀹炵幇锛坴4 澧炲己鐗堬級銆?
    2026-07-26 v4 浼樺寲绛栫暐锛堟寜 searxng浼樺寲.md 娣卞害澧炲己锛夛細
    1. 鏀寔 language 鍙傛暟锛堜腑鏂囨悳绱㈠甫 language=zh锛屽惁鍒欒繑鍥炶嫳鏂囧崰澶уご锛?    2. 鏀寔 time_range 鍙傛暟锛堥伩鍏嶆姄鍥炰笁骞村墠鐨?stale 缁撴灉锛?    3. 鏀寔 deep_search 妯″紡锛堣嚜鍔ㄥ鍏抽敭璇嶅苟琛屾悳绱級
    4. 澧炲ぇ max_results 榛樿鍊硷紙15鈫?0锛?    5. 澶氭簮骞惰锛歞irect_multi_search + SearXNG 澶氱被鍒苟琛?    6. 鑷姩鏌ヨ鏀瑰啓锛歞eep_search 妯″紡涓嬩粠鍘熸煡璇㈡淳鐢熷涓浉鍏冲叧閿瘝

    涓夐樁娈电瓥鐣ワ紙涓浗缃戠粶鐜锛夛細
    1. 浼樺厛璋冪敤 direct_multi_search锛堢洿鎺?Bing/Sogou/360 HTML 瑙ｆ瀽锛屾渶鍙潬锛?    2. 鍚屾椂骞惰璋冪敤 SearXNG 澶氱被鍒悳绱紙瑕嗙洊 news/images/files/it 绛夛級
    3. SearXNG 涔?0 鏉℃椂杩斿洖绌虹粨鏋滐紙璁?LLM 鍐冲畾鏄惁鎹㈠叧閿瘝鎴栫粨鏉燂級
    """
    if _ot is None:
        return json.dumps({"error": "osint_tools 妯″潡鏈姞杞?}, ensure_ascii=False)
    try:
        from concurrent.futures import ThreadPoolExecutor, as_completed

        # ============================================================
        # v4: 娣卞害鎼滅储妯″紡 - 鑷姩娲剧敓澶氫釜鐩稿叧鍏抽敭璇嶅苟琛屾悳绱?        # ============================================================
        if deep_search:
            # 浠庡師鏌ヨ娲剧敓澶氫釜鐩稿叧鍏抽敭璇嶏紙绠€鍗曡鍒欙細鍒嗚瘝+缁勫悎锛?            derived_queries = _derive_search_queries(query)
            logger.info(
                "[tool:web_search] deep_search 妯″紡: query=%s, 娲剧敓 %d 涓叧閿瘝",
                query, len(derived_queries),
            )

            all_deep_results = []
            sources_tried = []

            # 骞惰鎼滅储鎵€鏈夋淳鐢熷叧閿瘝锛堟瘡涓叧閿瘝閮借蛋 direct_multi + SearXNG锛?            with ThreadPoolExecutor(max_workers=5) as executor:
                futures = {
                    executor.submit(_single_web_search, q, categories, max_results, pageno, language, time_range): q
                    for q in derived_queries
                }
                for future in as_completed(futures):
                    q = futures[future]
                    try:
                        result_str = future.result()
                        result_data = json.loads(result_str)
                        if result_data.get("count", 0) > 0:
                            all_deep_results.extend(result_data.get("results", []))
                            sources_tried.append({
                                "query": q,
                                "count": result_data.get("count", 0),
                                "tool": result_data.get("tool", "unknown"),
                            })
                    except Exception as e:
                        logger.warning("[tool:web_search] deep_search 娲剧敓鏌ヨ %s 澶辫触: %s", q, str(e)[:100])

            # 鍘婚噸锛堟寜 URL锛?            seen_urls = set()
            deduped = []
            for item in all_deep_results:
                url = item.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    deduped.append(item)
                elif not url:
                    deduped.append(item)

            result = {
                "success": bool(deduped),
                "results": deduped[:max_results * 3],  # 娣卞害鎼滅储杩斿洖 3 鍊嶇粨鏋?                "count": len(deduped[:max_results * 3]),
                "tool": "deep_web_search",
                "query": query,
                "categories": categories,
                "language": language,
                "time_range": time_range,
                "derived_queries": derived_queries,
                "sources_tried": sources_tried,
                "deep_search": True,
            }
            logger.info(
                "[tool:web_search] deep_search 瀹屾垚: query=%s, 娲剧敓 %d 鍏抽敭璇? 鍘婚噸鍚?%d 鏉?,
                query, len(derived_queries), result["count"],
            )
            return _truncate_result(result, max_chars=30000)  # 娣卞害鎼滅储鍏佽鏇村ぇ杈撳嚭

        # ============================================================
        # 鏅€氭ā寮忥細鍗曟鎼滅储
        # ============================================================
        return _single_web_search(query, categories, max_results, pageno, language, time_range)

    except Exception as e:
        logger.warning("[tool:web_search] 澶辫触: %s", e)
        return json.dumps({"error": str(e)[:200], "success": False}, ensure_ascii=False)


def _derive_search_queries(query: str) -> List[str]:
    """浠庡師鏌ヨ娲剧敓澶氫釜鐩稿叧鎼滅储鍏抽敭璇嶏紙v4 娣卞害鎼滅储杈呭姪鍑芥暟锛夈€?
    绛栫暐锛?    1. 淇濈暀鍘熸煡璇?    2. 鎻愬彇鍏抽敭鍚嶈瘝缁勫悎
    3. 涓嫳鏂囪浆鎹紙濡傛湁鑻辨枃鍗曡瘝锛?    4. 娣诲姞甯歌淇グ璇嶏紙news, 2025, 2026, 娉勯湶, etc.锛?    """
    queries = [query]  # 鍘熸煡璇?
    # 绠€鍗曞垎璇嶏紙鎸夌┖鏍硷級
    parts = query.split()
    if len(parts) > 1:
        # 娣诲姞鍚勯儴鍒嗗崟鐙悳绱?        for part in parts:
            if len(part) > 1 and part not in queries:
                queries.append(part)

    # 娣诲姞骞翠唤淇グ锛堝綋鍓嶅勾浠斤級
    import datetime
    current_year = datetime.datetime.now().year
    year_queries = [f"{query} {current_year}", f"{query} {current_year - 1}"]
    for yq in year_queries:
        if yq not in queries:
            queries.append(yq)

    # 娣诲姞 news 淇グ
    news_query = f"{query} news"
    if news_query not in queries:
        queries.append(news_query)

    # 闄愬埗娲剧敓鏌ヨ鏁伴噺锛堥伩鍏嶈繃澶氾級
    return queries[:6]  # 鏈€澶?6 涓淳鐢熸煡璇?

def _single_web_search(query: str, categories: str = "general", max_results: int = 20,
                       pageno: int = 1, language: str = "zh-CN",
                       time_range: str = "") -> str:
    """鍗曟鏄庣綉鎼滅储锛坴4: 浠?_tool_web_search 鎶藉彇锛屾敮鎸?language 鍜?time_range锛夈€?
    涓夐樁娈电瓥鐣ワ細
    1. 浼樺厛 direct_multi_search锛堟渶鍙潬锛?    2. 鍥為€€ SearXNG 澶氱被鍒苟琛屾悳绱紙甯?language 鍜?time_range 鍙傛暟锛?    3. 鍏滃簳 direct_multi_search
    """
    try:
        from concurrent.futures import ThreadPoolExecutor, as_completed

        # ============================================================
        # 闃舵 1: 浼樺厛 direct_multi_search锛堟渶鍙潬锛?        # ============================================================
        if categories in ("general", "web", ""):
            try:
                direct_result = _ot.direct_multi_search(query, limit=max_results)
                if direct_result.get("success") and direct_result.get("count", 0) > 0:
                    logger.info(
                        "[tool:web_search] query=%s, direct_multi 鍛戒腑 %d 鏉?,
                        query, direct_result["count"],
                    )
                    direct_result["query"] = query
                    direct_result["categories"] = categories
                    direct_result["language"] = language
                    direct_result["time_range"] = time_range
                    return _truncate_result(direct_result)
                logger.info(
                    "[tool:web_search] query=%s, direct_multi 0 鏉★紝鍥為€€ SearXNG",
                    query,
                )
            except Exception as e:
                logger.warning(
                    "[tool:web_search] direct_multi 寮傚父锛屽洖閫€ SearXNG: %s",
                    str(e)[:150],
                )

        # ============================================================
        # 闃舵 2: SearXNG 澶氱被鍒苟琛屾悳绱紙v4: 甯?language 鍜?time_range锛?        # ============================================================
        if categories in ("general", "web", ""):
            # general 绫诲埆鏃跺苟琛屾悳绱㈠涓被鍒紙瑕嗙洊鏇村箍锛?            fallback_categories = ["general", "news", "images", "it"]
        else:
            fallback_categories = [categories]

        per_cat_limit = max(max_results // 2, 10)  # v4: 5鈫?0锛屾瘡涓被鍒繑鍥炴洿澶?        all_results = []
        categories_tried = []

        def _search_cat(cat: str):
            try:
                # v4: 浼犻€?language 鍜?time_range 鍙傛暟
                r = _ot.searxng_search(
                    query, categories=cat, limit=per_cat_limit, pageno=pageno,
                    language=language, time_range=time_range,
                )
                return cat, r.get("results", []), r.get("count", 0)
            except Exception as e:
                logger.debug("[tool:web_search] SearXNG 绫诲埆 %s 澶辫触: %s", cat, str(e)[:100])
                return cat, [], 0

        # 骞惰鎼滅储锛坴4: max_workers=4锛屽姞蹇悳绱級
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {executor.submit(_search_cat, cat): cat for cat in fallback_categories}
            for future in as_completed(futures):
                cat, results, cnt = future.result()
                categories_tried.append(cat)
                if cnt > 0:
                    all_results.extend(results)
                    logger.info("[tool:web_search] SearXNG 绫诲埆 %s 鍛戒腑 %d 鏉?, cat, cnt)

        # 濡傛灉 SearXNG 涔?0 鏉★紝涓?categories 涓嶆槸 general锛堥伩鍏嶉噸澶嶈皟鐢級锛?        # 鍐嶅皾璇?direct_multi_search 浣滀负鏈€鍚庡厹搴?        if not all_results and categories not in ("general", "web", ""):
            try:
                direct_result = _ot.direct_multi_search(query, limit=max_results)
                if direct_result.get("success") and direct_result.get("count", 0) > 0:
                    logger.info(
                        "[tool:web_search] query=%s, SearXNG 0 鏉★紝direct_multi 鍏滃簳鍛戒腑 %d 鏉?,
                        query, direct_result["count"],
                    )
                    direct_result["query"] = query
                    direct_result["categories"] = categories
                    direct_result["language"] = language
                    direct_result["time_range"] = time_range
                    direct_result["searxng_categories_tried"] = categories_tried
                    return _truncate_result(direct_result)
            except Exception as e:
                logger.warning("[tool:web_search] 鍏滃簳 direct_multi 寮傚父: %s", str(e)[:150])

        if all_results:
            # 鍘婚噸锛堟寜 URL锛?            seen_urls = set()
            deduped = []
            for item in all_results:
                url = item.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    deduped.append(item)
                elif not url:
                    deduped.append(item)

            result = {
                "success": True,
                "results": deduped[:max_results],
                "count": len(deduped[:max_results]),
                "tool": "searxng_search",
                "categories_tried": categories_tried,
                "fallback": True,
                "parallel": True,
                "query": query,
                "language": language,
                "time_range": time_range,
            }
            logger.info("[tool:web_search] query=%s, SearXNG 骞惰鍛戒腑 %d 鏉?, query, result["count"])
            return _truncate_result(result)

        # 鎵€鏈夋柟娉曢兘 0 鏉?        result = {
            "success": True,
            "results": [],
            "count": 0,
            "tool": "web_search_exhausted",
            "categories_tried": categories_tried,
            "fallback": True,
            "parallel": True,
            "query": query,
            "language": language,
            "time_range": time_range,
            "note": "direct_multi + SearXNG 鍧囨棤缁撴灉锛屽缓璁崲鍏抽敭璇嶆垨缁撴潫鎼滅储",
        }
        logger.info("[tool:web_search] query=%s, 鍛戒腑 0 鏉★紙direct_multi + SearXNG 鍧囨棤缁撴灉锛?, query)
        return _truncate_result(result)
    except Exception as e:
        logger.warning("[tool:web_search] _single_web_search 澶辫触: %s", e)
        return json.dumps({"error": str(e)[:200], "success": False}, ensure_ascii=False)


def _tool_darkweb_search(query: str, max_results: int = 50) -> str:
    """鏆楃綉鎼滅储宸ュ叿瀹炵幇锛坴5 澧炲己鐗堬細鑱氬悎鎵€鏈夋殫缃?鏄庣綉褰卞瓙"婧愶級銆?
    鎸?鏆楃綉鎼滅储浼樺寲.md"鏂规锛岃皟鐢?comprehensive_darkweb_search 鑱氬悎锛?    - SearXNG onions 绫诲埆
    - Ahmia.fi锛堟渶澶ф殫缃戞悳绱㈠紩鎿庯級
    - DarkSearch.io
    - OnionTree 寮€婧?.onion 浠撳簱
    - ransomwatch 鍕掔储杞欢鍥紮鐩戞帶

    涓嶆帴鍏?Tor锛屼粎浣跨敤鏄庣綉鍙闂殑鏆楃綉"鎶曞奖"鏁版嵁婧愩€?    """
    if _ot is None:
        return json.dumps({"error": "osint_tools 妯″潡鏈姞杞?}, ensure_ascii=False)
    try:
        # v5: 浼樺厛璋冪敤 comprehensive_darkweb_search锛堣仛鍚堟墍鏈夋殫缃戞簮锛?        if hasattr(_ot, "comprehensive_darkweb_search"):
            result = _ot.comprehensive_darkweb_search(query, limit=max_results)
            logger.info(
                "[tool:darkweb_search] v5 缁煎悎鎼滅储: query=%s, 鍛戒腑 %d 鏉? 婧?%s",
                query, result.get("count", 0), result.get("sources_tried", []),
            )
            return _truncate_result(result, max_chars=20000)
        # 鍏滃簳锛氭棫鐗堝崟婧愭悳绱?        result = _ot.searxng_darkweb_search(query, limit=max_results)
        logger.info("[tool:darkweb_search] 鍏滃簳鍗曟簮鎼滅储: query=%s, 鍛戒腑 %d 鏉?, query, result.get("count", 0))
        return _truncate_result(result)
    except Exception as e:
        logger.warning("[tool:darkweb_search] 澶辫触: %s", e)
        return json.dumps({"error": str(e)[:200], "success": False}, ensure_ascii=False)


def _tool_wayback_search(query: str, max_results: int = 10) -> str:
    """Wayback Machine 鍘嗗彶蹇収鎼滅储銆?""
    if _ot is None:
        return json.dumps({"error": "osint_tools 妯″潡鏈姞杞?}, ensure_ascii=False)
    try:
        result = _ot.wayback_search(query, limit=max_results)
        logger.info("[tool:wayback_search] query=%s, 鍛戒腑 %d 鏉?, query, result.get("count", 0))
        return _truncate_result(result)
    except Exception as e:
        logger.warning("[tool:wayback_search] 澶辫触: %s", e)
        return json.dumps({"error": str(e)[:200], "success": False}, ensure_ascii=False)


def _tool_username_search(username: str) -> str:
    """鐢ㄦ埛鍚嶆悳绱紙绀句氦璐﹀彿鏋氫妇锛夈€?""
    if _ot is None:
        return json.dumps({"error": "osint_tools 妯″潡鏈姞杞?}, ensure_ascii=False)
    try:
        # 鍔ㄦ€佹娴嬪彲鐢ㄥ伐鍏?        available_tools = []
        for tname, tfunc in [("maigret", _ot.maigret), ("sherlock", _ot.sherlock),
                              ("blackbird", _ot.blackbird)]:
            if _ot._check_tool(tname):
                available_tools.append(tfunc)
                break  # 鍙敤绗竴涓彲鐢ㄧ殑宸ュ叿锛岄伩鍏嶉噸澶嶆悳绱?
        if not available_tools:
            return json.dumps({
                "success": True,
                "results": [],
                "count": 0,
                "note": "鎵€鏈夌敤鎴峰悕鎼滅储宸ュ叿锛坢aigret/sherlock/blackbird锛夊潎鏈畨瑁?,
            }, ensure_ascii=False)

        result = available_tools[0](username)
        logger.info("[tool:username_search] username=%s, 鍛戒腑 %d 鏉?, username,
                    result.get("count", 0))
        return _truncate_result(result, max_chars=10000)
    except Exception as e:
        logger.warning("[tool:username_search] 澶辫触: %s", e)
        return json.dumps({"error": str(e)[:200], "success": False}, ensure_ascii=False)


def _tool_email_search(email: str) -> str:
    """閭鎼滅储锛堣处鍙峰綊灞?+ 娉勯湶鏌ヨ锛夈€?""
    if _ot is None:
        return json.dumps({"error": "osint_tools 妯″潡鏈姞杞?}, ensure_ascii=False)
    try:
        results = {"email": email, "registrations": [], "breaches": []}

        # Holehe 鏌ヨ娉ㄥ唽缃戠珯锛堝鏋滃彲鐢級
        if _ot._check_tool("holehe"):
            try:
                holehe_result = _ot.holehe(email)
                results["registrations"] = holehe_result.get("results", [])
            except Exception as e:
                results["holehe_error"] = str(e)[:100]

        # 娉勯湶鏌ヨ
        try:
            hibp = _ot.haveibeenpwned_search(email)
            results["breaches"].extend(hibp.get("breaches", []))
        except Exception:
            pass

        try:
            intelx = _ot.intelx_search(email)
            results["breaches"].extend(intelx.get("results", []))
        except Exception:
            pass

        try:
            breach = _ot.breachdirectory_search(email)
            results["breaches"].extend(breach.get("results", []))
        except Exception:
            pass

        logger.info("[tool:email_search] email=%s, 娉ㄥ唽=%d, 娉勯湶=%d",
                    email, len(results["registrations"]), len(results["breaches"]))
        return _truncate_result(results, max_chars=8000)
    except Exception as e:
        logger.warning("[tool:email_search] 澶辫触: %s", e)
        return json.dumps({"error": str(e)[:200], "success": False}, ensure_ascii=False)


def _tool_domain_search(domain: str) -> str:
    """鍩熷悕/缃戠珯鎯呮姤鎼滅储銆?""
    if _ot is None:
        return json.dumps({"error": "osint_tools 妯″潡鏈姞杞?}, ensure_ascii=False)
    try:
        results = {"domain": domain, "subdomains": [], "dns": [], "emails": []}

        # theHarvester锛堝鏋滃彲鐢級
        if _ot._check_tool("theharvester"):
            try:
                harvester_result = _ot.theharvester(domain)
                results["subdomains"] = harvester_result.get("subdomains", [])
                results["emails"] = harvester_result.get("emails", [])
            except Exception as e:
                results["harvester_error"] = str(e)[:100]

        # 閫氳繃 SearXNG 鎼滅储瀛愬煙鍚?        try:
            subdomain_result = _ot.searxng_search(f"site:*.{domain}", categories="general", limit=20)
            results["searxng_subdomains"] = subdomain_result.get("results", [])
        except Exception:
            pass

        logger.info("[tool:domain_search] domain=%s, 瀛愬煙鍚?%d", domain, len(results["subdomains"]))
        return _truncate_result(results, max_chars=8000)
    except Exception as e:
        logger.warning("[tool:domain_search] 澶辫触: %s", e)
        return json.dumps({"error": str(e)[:200], "success": False}, ensure_ascii=False)


def _tool_image_search(query: str, max_results: int = 20) -> str:
    """鍥剧墖鎼滅储銆?""
    if _ot is None:
        return json.dumps({"error": "osint_tools 妯″潡鏈姞杞?}, ensure_ascii=False)
    try:
        result = _ot.searxng_search(query, categories="images", limit=max_results)
        logger.info("[tool:image_search] query=%s, 鍛戒腑 %d 鏉?, query, result.get("count", 0))
        return _truncate_result(result, max_chars=6000)
    except Exception as e:
        logger.warning("[tool:image_search] 澶辫触: %s", e)
        return json.dumps({"error": str(e)[:200], "success": False}, ensure_ascii=False)


def _tool_leak_search(query: str) -> str:
    """鏁版嵁娉勯湶鏌ヨ锛坴5 澧炲己鐗堬細鑱氬悎鎵€鏈夊厤璐规硠闇插簱婧愶級銆?
    鎸?鏆楃綉鎼滅储浼樺寲.md"鏂规锛岃皟鐢?comprehensive_leak_search 鑱氬悎锛?    - HIBP (HaveIBeenPwned)
    - IntelX (IntelligenceX)
    - BreachDirectory
    - DeHashed 鍏嶈垂妗?    - Hudson Rock stealer logs
    - Snusbase 鍏嶈垂妗?    - Leakedpassword.com
    - dump-hub锛堟湰鍦版墭绠★紝濡傚彲鐢級
    - Leaky锛堟湰鍦?stealer logs锛屽鍙敤锛?    """
    if _ot is None:
        return json.dumps({"error": "osint_tools 妯″潡鏈姞杞?}, ensure_ascii=False)
    try:
        # v5: 浼樺厛璋冪敤 comprehensive_leak_search锛堣仛鍚堟墍鏈夋硠闇插簱婧愶級
        if hasattr(_ot, "comprehensive_leak_search"):
            result = _ot.comprehensive_leak_search(query, limit=50)
            logger.info(
                "[tool:leak_search] v5 缁煎悎鏌ヨ: query=%s, 娉勯湶=%d, 婧?%s",
                query, result.get("count", 0), result.get("sources", []),
            )
            return _truncate_result(result, max_chars=20000)

        # 鍏滃簳锛氭棫鐗堜笁婧愯仛鍚?        results = {"query": query, "sources": [], "breaches": []}
        try:
            hibp = _ot.haveibeenpwned_search(query)
            if hibp.get("breaches"):
                results["breaches"].extend(hibp["breaches"])
                results["sources"].append({"source": "hibp", "count": len(hibp["breaches"])})
        except Exception:
            pass
        try:
            intelx = _ot.intelx_search(query)
            if intelx.get("results"):
                results["breaches"].extend(intelx["results"])
                results["sources"].append({"source": "intelx", "count": len(intelx["results"])})
        except Exception:
            pass
        try:
            breach = _ot.breachdirectory_search(query)
            if breach.get("results"):
                results["breaches"].extend(breach["results"])
                results["sources"].append({"source": "breachdirectory", "count": len(breach["results"])})
        except Exception:
            pass
        logger.info("[tool:leak_search] 鍏滃簳涓夋簮鏌ヨ: query=%s, 娉勯湶=%d, 婧?%s",
                    query, len(results["breaches"]), results["sources"])
        return _truncate_result(results, max_chars=8000)
    except Exception as e:
        logger.warning("[tool:leak_search] 澶辫触: %s", e)
        return json.dumps({"error": str(e)[:200], "success": False}, ensure_ascii=False)


def _tool_fetch_url(url: str, max_length: int = 6000) -> str:
    """鎵撳紑缃戦〉骞舵彁鍙栨鏂囥€?""
    import urllib.request
    import urllib.error
    from html.parser import HTMLParser

    class _TextExtractor(HTMLParser):
        def __init__(self):
            super().__init__()
            self.text_parts: List[str] = []
            self._skip = False

        def handle_starttag(self, tag, attrs):
            if tag in ("script", "style", "noscript", "head"):
                self._skip = True

        def handle_endtag(self, tag):
            if tag in ("script", "style", "noscript", "head"):
                self._skip = False

        def handle_data(self, data):
            if not self._skip:
                text = data.strip()
                if text:
                    self.text_parts.append(text)

    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8",
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read(200000).decode("utf-8", errors="ignore")  # 鏈€澶氳 200KB

        extractor = _TextExtractor()
        extractor.feed(raw)
        text = "\n".join(extractor.text_parts)

        # 娓呯悊澶氫綑绌鸿
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        text = "\n".join(lines)

        if len(text) > max_length:
            text = text[:max_length] + f"\n...[鎴柇锛屽師濮嬮暱搴?{len(text)} 瀛楃]"

        logger.info("[tool:fetch_url] url=%s, 鎻愬彇 %d 瀛楃", url, len(text))
        return json.dumps({
            "url": url,
            "content": text,
            "length": len(text),
            "success": True,
        }, ensure_ascii=False)
    except urllib.error.HTTPError as e:
        logger.warning("[tool:fetch_url] HTTP 閿欒: %s - %s", url, e)
        return json.dumps({"url": url, "error": f"HTTP {e.code}: {e.reason}", "success": False},
                          ensure_ascii=False)
    except Exception as e:
        logger.warning("[tool:fetch_url] 澶辫触: %s - %s", url, e)
        return json.dumps({"url": url, "error": str(e)[:200], "success": False},
                          ensure_ascii=False)


def _tool_finish_search(report: str, confidence: float = 0.7, coverage: str = "") -> str:
    """缁撴潫鎼滅储宸ュ叿锛堜俊鍙峰伐鍏凤紝瀹為檯澶勭悊鍦?agent loop 涓級銆?""
    return json.dumps({
        "finished": True,
        "report_length": len(report),
        "confidence": confidence,
        "coverage": coverage,
    }, ensure_ascii=False)


# ============================================================================
# 涓婁笅鏂囩鐞嗭紙鍙傝€冧富椤圭洰鍒嗙骇鍘嬬缉鏈哄埗锛?# ============================================================================

def _estimate_tokens(text: str) -> int:
    """浼扮畻鏂囨湰 token 鏁帮紙涓枃 1 瀛?鈮?1.5 token锛岃嫳鏂?4 瀛楃 鈮?1 token锛夈€?""
    if not text:
        return 0
    cn_count = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
    en_count = len(text) - cn_count
    return int(cn_count * 1.5 + en_count / 4)


def _estimate_message_tokens(msg: Dict) -> int:
    """浼扮畻鍗曟潯娑堟伅鐨?token 鏁般€?""
    content = msg.get("content", "")
    if isinstance(content, list):
        # 澶氭ā鎬佹秷鎭?        text = " ".join(p.get("text", "") for p in content if isinstance(p, dict))
    else:
        text = str(content)
    return _estimate_tokens(text) + 4  # role 鍜屾牸寮忓紑閿€


def _compress_tool_message(msg: Dict) -> None:
    """鍘嬬缉 tool 缁撴灉涓烘憳瑕侊紙L1 鍘嬬缉锛夈€?""
    content = msg.get("content", "")
    if not isinstance(content, str):
        return
    try:
        data = json.loads(content)
    except Exception:
        # 闈?JSON锛屾埅鏂埌 200 瀛楃
        if len(content) > 200:
            msg["content"] = content[:200] + "...[宸插帇缂"
        return

    if isinstance(data, dict):
        # 淇濈暀鍏抽敭瀛楁
        simplified = {
            "success": data.get("success", True),
            "count": data.get("count", 0),
            "error": str(data.get("error", ""))[:100] if data.get("error") else None,
        }
        # 濡傛灉鏈?results锛屽彧淇濈暀鍓?3 鏉℃爣棰?        results = data.get("results", [])
        if results and isinstance(results, list):
            simplified["top_results"] = [
                {"title": r.get("title", "")[:80], "url": r.get("url", "")}
                for r in results[:3] if isinstance(r, dict)
            ]
        msg["content"] = json.dumps(simplified, ensure_ascii=False)


def _compress_messages(messages: List[Dict], context_window: int) -> Tuple[List[Dict], float]:
    """涓婁笅鏂囧垎绾у帇缂╋紙鍙傝€冧富椤圭洰锛夈€?
    瑙勫垯锛?      - 绱鍗犳瘮 <= 10%锛氫笉鍘嬬缉
      - 10% < 绱鍗犳瘮 <= 60%锛氬鏃ф秷鎭腑鐨?tool 缁撴灉鍙繚鐣欐憳瑕?      - 绱鍗犳瘮 > 60%锛氬鏃ф秷鎭繘涓€姝ユ埅鏂?assistant 鍐呭
    """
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
            # Level 2锛氭埅鏂?assistant 鍐呭鍒?500 瀛楃
            if msg.get("role") == "assistant":
                content = msg.get("content", "")
                if isinstance(content, str) and len(content) > 500:
                    msg["content"] = content[:500] + "...[宸插帇缂"
                    level2_applied += 1
            # Level 2 涔熷寘鍚?Level 1 鐨?tool 鍘嬬缉
            if msg.get("role") == "tool":
                _compress_tool_message(msg)
                level1_applied += 1
        elif ratio > 0.1:
            # Level 1锛歵ool 缁撴灉鎽樿鍖?            if msg.get("role") == "tool":
                _compress_tool_message(msg)
                level1_applied += 1

    compressed_tokens = sum(_estimate_message_tokens(m) for m in compressed)
    compression_rate = (original_tokens - compressed_tokens) / original_tokens if original_tokens > 0 else 0.0
    compression_rate = max(0.0, min(1.0, compression_rate))

    logger.info(
        "[Context Compress] 绐楀彛 %d, 鍘熷 %d tokens, 鍘嬬缉鍚?%d tokens, 鍘嬬缉鐜?%.1f%%, L1=%d, L2=%d",
        context_window, original_tokens, compressed_tokens, compression_rate * 100,
        level1_applied, level2_applied,
    )
    return compressed, compression_rate


# ============================================================================
# LangGraph 鐘舵€佸畾涔?# ============================================================================

def _initial_state(query: str, case_id: str = "", inv_id: str = "") -> Dict[str, Any]:
    """鍒濆鐘舵€併€?""
    return {
        # 杈撳叆
        "query": query,
        "case_id": case_id,
        "inv_id": inv_id,
        # 瀵硅瘽鍘嗗彶锛堢敤浜?LLM 璋冪敤锛?        "messages": [],
        # 宸ュ叿璋冪敤缁熻
        "tool_calls_count": 0,
        "tools_used": [],
        # 鎼滅储缁撴灉绱Н
        "all_findings": [],
        "all_sources": set(),
        # 杩涘害
        "phase": "planner",  # planner/searcher/reviewer/writer/done
        "turn": 0,
        "progress": 0,
        # 鏈€缁堟姤鍛?        "final_report": "",
        "confidence": 0.0,
        "coverage": "",
        # 閿欒
        "errors": [],
        "status": "running",
    }


# ============================================================================
# AI Agent 鏍稿績锛氬伐鍏疯皟鐢ㄥ惊鐜?# ============================================================================

def _build_system_prompt(query: str) -> str:
    """鏋勫缓绯荤粺鎻愮ず璇嶏紝鎸囧 LLM 鍒跺畾鎼滅储绛栫暐銆?""
    return f"""浣犳槸 SENTINEL-OSINT 鐨勯甯皟鏌ュ憳锛屼竴浣嶇粡楠屼赴瀵岀殑 OSINT锛堝紑婧愭儏鎶ワ級涓撳銆?
# 璋冩煡浠诲姟
鐢ㄦ埛鐨勬煡璇細{query}

# 浣犵殑鑱岃矗
1. **鍒嗘瀽鏌ヨ**锛氳瘑鍒皟鏌ョ洰鏍囷紙浜哄悕/浜嬩欢/浜у搧/缁勭粐锛夊拰鍏抽敭缁村害
2. **鍒跺畾鎼滅储绛栫暐**锛氫粠澶氫釜瑙掑害鐢熸垚鎼滅储鍏抽敭璇嶏紝瑕嗙洊鎵€鏈夊彲鑳界殑缁村害
3. **璋冪敤宸ュ叿**锛氫娇鐢ㄦ彁渚涚殑宸ュ叿闆嗚繘琛屾槑缃戞悳绱€佹殫缃戞悳绱€佸巻鍙插揩鐓с€佺敤鎴峰悕/閭/鍩熷悕鎼滅储绛?4. **澶勭悊缁撴灉**锛氬垎鏋愬伐鍏疯繑鍥炵殑淇℃伅锛屾彁鍙栧叧閿儏鎶?5. **鍒ゆ柇鍏呭垎鎬?*锛氳瘎浼颁俊鎭槸鍚﹁冻澶熷叏闈€佸彲闈狅紝涓嶅鍒欑户缁悳绱?6. **鐢熸垚鎶ュ憡**锛氫俊鎭厖鍒嗗悗璋冪敤 finish_search 鎻愪氦缁撴瀯鍖栨姤鍛?
# 鎼滅储绛栫暐鎸囧崡锛堜汉鍚嶈皟鏌ョず渚嬶級
褰撹皟鏌ヤ竴涓汉锛堝"榄忓瓙鍗?锛夋椂锛屽簲璇ヨ鐩栦互涓嬬淮搴︼細
- **鍩烘湰淇℃伅**锛氫汉鍚嶃€佸勾榫勩€佹€у埆銆佹墍鍦ㄥ湴
- **鏁欒偛鑳屾櫙**锛氬鏍°€佸闄€佷笓涓氥€佸叆瀛﹀勾浠姐€佹瘯涓氳鏂?- **宸ヤ綔淇℃伅**锛氬叕鍙搞€佽亴浣嶃€佽亴涓氱粡鍘?- **绀句氦璐﹀彿**锛氬井鍗氥€佺煡涔庛€丅绔欍€丟itHub銆乀witter銆丩inkedIn
- **鍏紑娲诲姩**锛氭瘮璧涖€佹紨璁层€佸彂琛ㄨ鏂囥€佸獟浣撴姤閬?- **鐓х墖鍥剧墖**锛氳瘉浠剁収銆佹椿鍔ㄧ収銆佺敓娲荤収
- **娉勯湶鏁版嵁**锛氶偖绠辨硠闇层€佸瘑鐮佹硠闇层€佷釜浜轰俊鎭硠闇?- **鍏宠仈缃戠粶**锛氬悓瀛︺€佸悓浜嬨€佸悎浣滆€呫€佹湅鍙?- **鍘嗗彶蹇収**锛氬凡鍒犻櫎鐨勯〉闈€佸巻鍙叉椿鍔?
# 鎼滅储绛栫暐鎸囧崡锛堜簨浠惰皟鏌ョず渚嬶級
褰撹皟鏌ヤ竴涓簨浠讹紙濡?iPhone 18 娉勯湶"锛夋椂锛屽簲璇ヨ鐩栵細
- **浜嬩欢姒傚喌**锛氭椂闂淬€佸湴鐐广€佷汉鐗┿€佺粡杩?- **娉勯湶娓犻亾**锛氭簮澶淬€佷紶鎾矾寰勩€佸奖鍝嶈寖鍥?- **娉勯湶鍐呭**锛氳鏍笺€佸弬鏁般€佸浘鐗囥€佹枃妗?- **瀹樻柟鍥炲簲**锛氬０鏄庛€佽瘔璁笺€佽皟鏌?- **甯傚満褰卞搷**锛氳偂浠枫€佺珵鍝併€佺敤鎴峰弽搴?- **鎶€鏈垎鏋?*锛氬彲淇″害銆佺湡瀹炴€с€佹妧鏈粏鑺?- **鍘嗗彶鑳屾櫙**锛氱被浼间簨浠躲€佽涓氭儻渚?- **鏆楃綉璁ㄨ**锛氶粦瀹㈣鍧涖€佸湴涓嬪競鍦?
# 宸ュ叿浣跨敤寤鸿
- `web_search`锛氭槑缃戞悳绱紝浣跨敤鐭叧閿瘝锛屽瑙掑害澶氭璋冪敤
- `darkweb_search`锛氭殫缃戞悳绱紝寤鸿鐢ㄨ嫳鏂囧叧閿瘝
- `wayback_search`锛氬巻鍙插揩鐓э紝鐢ㄤ簬鑾峰彇宸插垹闄ら〉闈?- `username_search`锛氱敤鎴峰悕鎼滅储锛岄渶瑕佸凡鐭ョ敤鎴峰悕
- `email_search`锛氶偖绠辨悳绱紝闇€瑕佸凡鐭ラ偖绠?- `domain_search`锛氬煙鍚嶆儏鎶ワ紝闇€瑕佸凡鐭ュ煙鍚?- `image_search`锛氬浘鐗囨悳绱紝鐢ㄤ簬鑾峰彇鐓х墖/鍥剧墖璇佹嵁
- `leak_search`锛氭硠闇叉煡璇紝鏌ヨ鏁版嵁娉勯湶
- `fetch_url`锛氳鍙栫綉椤垫鏂囷紝楠岃瘉鎼滅储鎽樿
- `finish_search`锛?*缁撴潫鎼滅储锛屾彁浜ゆ姤鍛婏紙蹇呴』璋冪敤锛?*

# 閲嶈鍘熷垯
- **涓嶈鐢ㄨ嚜鐒惰瑷€鍘熷彞鎼滅储**锛岃鎶婇棶棰樻敼鍐欐垚鐭叧閿瘝
- **澶氳搴︽悳绱?*锛氬悓涓€鐩爣鐢ㄤ笉鍚屽叧閿瘝澶氭鎼滅储
- **楠岃瘉淇℃伅**锛氬閲嶈淇℃伅鐢?fetch_url 楠岃瘉
- **鎸佺画浼樺寲**锛氭牴鎹凡鑾峰彇淇℃伅璋冩暣鎼滅储绛栫暐
- **缁撴瀯鍖栨姤鍛?*锛氭渶缁堟姤鍛婅缁撴瀯鍖栥€佹湁鏉ユ簮銆佹湁鍙俊搴﹁瘎绾?- **涓嶇紪閫?*锛氭墍鏈変俊鎭繀椤绘湁鏉ユ簮锛屾湭璇佸疄鐨勮鏍囨敞

# 浣曟椂璋冪敤 finish_search锛堝叧閿鍒欙紝蹇呴』閬靛畧锛?**蹇呴』鍦ㄤ互涓嬫儏鍐典箣涓€璋冪敤 finish_search 缁撴潫鎼滅储**锛?1. 宸茶皟鐢?5-8 娆?web_search锛屼笖鑷冲皯鏈?3 娆¤繑鍥炰簡闈炵┖缁撴灉
2. 宸茶幏鍙栬冻澶熶俊鎭兘鐢熸垚缁撴瀯鍖栨姤鍛婏紙鍝€曚俊鎭笉瀹屾暣锛?3. 杩炵画 2 娆℃悳绱㈣繑鍥?0 鏉＄粨鏋滐紙璇存槑璇ュ叧閿瘝鏃犳洿澶氱嚎绱級
4. 璋冪敤宸ュ叿鎬绘暟宸茶揪 10 娆★紙閬垮厤鏃犻檺鎼滅储锛?5. 鎵€鏈夌淮搴﹂兘宸叉悳绱㈣繃涓€閬嶏紙鍗充娇閮ㄥ垎缁村害鏃犵粨鏋滐級

**涓嶈鍦ㄤ互涓嬫儏鍐佃皟鐢?finish_search**锛?- 鍙皟鐢ㄤ簡 1-2 娆″伐鍏峰氨缁撴潫锛堥櫎闈炲凡鑾峰緱瀹屾暣绛旀锛?- 杩樻湁鏄庢樉鏈悳绱㈢殑缁村害锛堝浜哄悕璋冩煡鏈悳绱㈠鏍?绀句氦璐﹀彿锛?
# 馃毃 鏈€閲嶈瑙勫垯锛氬繀椤婚€氳繃 finish_search 宸ュ叿缁撴潫
**涓ョ鐩存帴杈撳嚭鏂囨湰鎶ュ憡锛?* 浣犲繀椤婚€氳繃璋冪敤 `finish_search` 宸ュ叿鏉ョ粨鏉熸悳绱㈠苟鎻愪氦鎶ュ憡銆?
- 鉁?姝ｇ‘鍋氭硶锛氳皟鐢?`finish_search(report="瀹屾暣鎶ュ憡鍐呭", confidence=0.7)`
- 鉂?閿欒鍋氭硶锛氱洿鎺ュ湪鍥炲涓緭鍑烘枃鏈紙绯荤粺浼氫涪寮冧綘鐨勫垎鏋愶級
- 鉂?閿欒鍋氭硶锛氬洖澶嶇┖鍐呭锛堢郴缁熶細鐢ㄥ厹搴曟姤鍛婁唬鏇匡級

**涓轰粈涔堝繀椤昏皟鐢?finish_search**锛?- 鐩存帴杈撳嚭鐨勬枃鏈彲鑳借 max_tokens 鎴柇锛堜笉瀹屾暣锛?- finish_search 鐨?report 鍙傛暟鍙互鎺ユ敹瀹屾暣鐨勯暱鎶ュ憡
- 绯荤粺鍙€氳繃 finish_search 鎺ユ敹浣犵殑瀹屾暣鍒嗘瀽

# 鎼滅储缁撴灉璐ㄩ噺鍒ゆ柇
- 濡傛灉 web_search 杩斿洖鐨勭粨鏋滄爣棰?URL 涓庢煡璇㈡槑鏄炬棤鍏筹紙濡傛煡璇?榄忓瓙鍗?杩斿洖鑹烘湳浣滃搧锛夛紝
  璇存槑璇ュ叧閿瘝鎼滅储澶辫触锛屽簲鎹㈠叧閿瘝鎴栦娇鐢?site: 璇硶闄愬畾鏉ユ簮
- 濡傛灉澶氭鎼滅储閮借繑鍥炴棤鍏崇粨鏋滐紝搴斿敖蹇皟鐢?finish_search 鎬荤粨宸茶幏鍙栫殑鐪熷疄淇℃伅
- 涓嶈琚棤鍏崇粨鏋滆瀵硷紝鍙彁鍙栦笌鏌ヨ鐪熸鐩稿叧鐨勪俊鎭?
# 鎶ュ憡鐢熸垚瑕佹眰锛坒inish_search 鐨?report 鍙傛暟锛?璋冪敤 finish_search 鏃讹紝report 鍙傛暟搴旇鍖呭惈锛?1. **姒傝堪**锛氳皟鏌ョ洰鏍囥€佽皟鏌ユ椂闂淬€佽皟鏌ユ柟娉?2. **鍏抽敭鍙戠幇**锛氭寜缁村害缁勭粐锛屾瘡涓彂鐜伴兘鏈夋潵婧愰摼鎺?3. **淇℃伅姹囨€?*锛氱粨鏋勫寲鏁寸悊宸茬煡淇℃伅
4. **鍙俊搴﹁瘎绾?*锛氭瘡涓俊鎭殑鍙俊搴︼紙楂?涓?浣庯級
5. **鏈壘鍒扮殑淇℃伅**锛氭槑纭爣娉ㄥ摢浜涚淮搴︽病鏈夋壘鍒颁俊鎭?6. **寤鸿**锛氳繘涓€姝ヨ皟鏌ョ殑鏂瑰悜

鐜板湪璇峰垎鏋愮敤鎴风殑鏌ヨ锛屽埗瀹氭悳绱㈢瓥鐣ワ紝寮€濮嬭皟鐢ㄥ伐鍏锋悳绱€?""


def _call_llm_with_tools(messages: List[Dict], tools: List[Dict],
                         temperature: float = 0.3) -> Tuple[Optional[str], List[Dict], str]:
    """璋冪敤 LLM 骞惰繑鍥?(content, tool_calls, finish_reason)銆?
    浣跨敤 OpenAI SDK 鐨勫伐鍏疯皟鐢ㄦ帴鍙ｃ€?    2026-07-25: 鍔犲叆閲嶈瘯鏈哄埗锛? 娆★紝鎸囨暟閫€閬匡級锛屽簲瀵?LM Studio 鐨?'terminated' 闂存瓏鎬ч敊璇€?    2026-07-25 v2: 杩斿洖 finish_reason锛屼究浜庝笂灞傚鐞?max_tokens 鎴柇鎯呭喌銆?    finish_reason 鍙栧€硷細
      - "stop": 姝ｅ父缁撴潫锛堟棤 tool_calls锛?      - "tool_calls": 璋冪敤浜嗗伐鍏?      - "length": 鍥?max_tokens 鎴柇锛堥渶瑕佷笂灞傚鐞嗭級
      - "content_filter": 鍐呭杩囨护
    """
    if not _HAS_OPENAI:
        raise RuntimeError("openai 鍖呮湭瀹夎锛屾棤娉曚娇鐢ㄥ伐鍏疯皟鐢?)

    # 涓婁笅鏂囧帇缂?    compressed_messages, rate = _compress_messages(messages, _CONTEXT_WINDOW)
    if rate > 0:
        logger.info("[llm_call] 涓婁笅鏂囧凡鍘嬬缉 %.1f%%", rate * 100)

    last_err: Optional[Exception] = None
    max_retries = 3

    for attempt in range(max_retries):
        try:
            # 姣忔閲嶈瘯鍒涘缓鏂?client锛堥伩鍏嶈繛鎺ュ鐢ㄩ棶棰橈級
            client = OpenAI(
                base_url=f"{_LLM_SERVER_URL}/v1",
                api_key=_LLM_API_KEY or "not-needed",
                timeout=_LLM_TIMEOUT,
            )

            response = client.chat.completions.create(
                model=_LLM_MODEL,
                messages=compressed_messages,
                tools=tools,
                tool_choice="auto",
                temperature=temperature,
                max_tokens=_LLM_MAX_TOKENS,
                stream=False,
                # 2026-07-26 v5: 鎵撳紑 qwen3.6 thinking 妯″紡锛堢敤鎴疯姹傚寮烘悳绱㈠己搴︼級
                # thinking 妯″紡璁?LLM 鍦ㄧ敓鎴愬伐鍏疯皟鐢?鎶ュ憡鍓嶈繘琛屾繁搴︽帹鐞嗭紝
                # 鏄捐憲鎻愬崌鎼滅储绛栫暐鍒跺畾銆佸叧閿瘝娲剧敓銆佷俊鎭叧鑱斿垎鏋愯兘鍔涖€?                # 256K 涓婁笅鏂囩獥鍙?+ 8192 max_tokens 瓒冲瀹圭撼 thinking (~4000 tokens) + content (~4000 tokens)銆?                # 娉ㄦ剰锛歵hinking 鍐呭浼氭秷鑰?max_tokens 閰嶉锛屼絾 LM Studio 瀹炴祴鍦?256K 涓婁笅鏂囦笅
                # 鎬濊€?+ 杈撳嚭鎬婚噺鍙帶锛屼笉浼氬鑷村唴瀹硅鎴柇銆?                extra_body={
                    "enable_thinking": True,
                    "chat_template_kwargs": {"enable_thinking": True},
                },
            )

            msg = response.choices[0].message
            content = msg.content or ""
            tool_calls = []
            finish_reason = getattr(response.choices[0], "finish_reason", "stop") or "stop"

            if msg.tool_calls:
                for tc in msg.tool_calls:
                    tool_calls.append({
                        "id": tc.id,
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    })

            logger.info("[llm_call] content_len=%d, tool_calls=%d, finish_reason=%s (attempt=%d)",
                        len(content), len(tool_calls), finish_reason, attempt + 1)
            return content, tool_calls, finish_reason

        except Exception as e:
            last_err = e
            err_str = str(e)[:200]
            if attempt < max_retries - 1:
                # 鎸囨暟閫€閬匡細2s, 4s
                wait = 2 ** (attempt + 1)
                logger.warning("[llm_call] LLM 璋冪敤澶辫触 (attempt=%d/%d): %s, %ds 鍚庨噸璇?,
                               attempt + 1, max_retries, err_str, wait)
                time.sleep(wait)
            else:
                logger.error("[llm_call] LLM 璋冪敤 %d 娆″潎澶辫触: %s", max_retries, err_str)

    raise last_err  # type: ignore


def _execute_tool(tool_name: str, arguments: Dict[str, Any]) -> str:
    """鎵ц鍗曚釜宸ュ叿璋冪敤锛岃繑鍥炵粨鏋滃瓧绗︿覆銆?""
    logger.info("[tool_exec] %s(%s)", tool_name, json.dumps(arguments, ensure_ascii=False)[:200])

    try:
        if tool_name == "web_search":
            return _tool_web_search(**arguments)
        elif tool_name == "darkweb_search":
            return _tool_darkweb_search(**arguments)
        elif tool_name == "wayback_search":
            return _tool_wayback_search(**arguments)
        elif tool_name == "username_search":
            return _tool_username_search(**arguments)
        elif tool_name == "email_search":
            return _tool_email_search(**arguments)
        elif tool_name == "domain_search":
            return _tool_domain_search(**arguments)
        elif tool_name == "image_search":
            return _tool_image_search(**arguments)
        elif tool_name == "leak_search":
            return _tool_leak_search(**arguments)
        elif tool_name == "fetch_url":
            return _tool_fetch_url(**arguments)
        elif tool_name == "finish_search":
            return _tool_finish_search(**arguments)
        else:
            return json.dumps({"error": f"鏈煡宸ュ叿: {tool_name}"}, ensure_ascii=False)
    except Exception as e:
        logger.error("[tool_exec] %s 鎵ц寮傚父: %s", tool_name, e)
        return json.dumps({"error": str(e)[:200], "success": False}, ensure_ascii=False)


def _agent_search_loop(query: str, state: Dict[str, Any],
                       progress_callback=None) -> Dict[str, Any]:
    """AI Agent 宸ュ叿璋冪敤寰幆锛堟牳蹇冿級銆?
    娴佺▼锛?    1. 鏋勫缓鍒濆 messages锛坰ystem + user锛?    2. 寰幆璋冪敤 LLM
    3. 濡傛灉鏈?tool_calls锛屾墽琛屽伐鍏峰苟鍥炰紶缁撴灉
    4. 濡傛灉璋冪敤 finish_search锛屾彁鍙栨姤鍛婂苟缁撴潫
    5. 濡傛灉鏃?tool_calls 涓旀棤 finish锛岀粨鏉燂紙閬垮厤姝诲惊鐜級
    6. 妫€鏌ヨ秴鏃跺拰娆℃暟闄愬埗

    Args:
        query: 鐢ㄦ埛鏌ヨ
        state: 璋冩煡鐘舵€?        progress_callback: 杩涘害鍥炶皟鍑芥暟 (phase, progress, message) -> None

    Returns:
        鏇存柊鍚庣殑 state
    """
    start_time = time.time()
    messages = state.get("messages", [])

    # 濡傛灉鏄涓€杞紝鏋勫缓鍒濆娑堟伅
    if not messages:
        system_prompt = _build_system_prompt(query)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"璇峰紑濮嬭皟鏌ワ細{query}\n\n鍒跺畾鎼滅储绛栫暐骞惰皟鐢ㄥ伐鍏峰紑濮嬫悳绱€?},
        ]
        state["messages"] = messages
        state["phase"] = "searcher"
        if progress_callback:
            progress_callback("searcher", 10, "AI Agent 寮€濮嬪埗瀹氭悳绱㈢瓥鐣?)

    tool_calls_count = state.get("tool_calls_count", 0)
    tools_used = state.get("tools_used", [])
    all_findings = state.get("all_findings", [])
    all_sources = state.get("all_sources", set())
    errors = state.get("errors", [])

    # 宸ュ叿璋冪敤寰幆
    for turn in range(_MAX_SEARCH_TURNS):
        # 妫€鏌ヨ秴鏃?        elapsed = time.time() - start_time
        if elapsed > _AGENT_TIMEOUT:
            logger.warning("[agent_loop] 瓒呮椂 %.0fs锛屽己鍒剁粨鏉?, elapsed)
            errors.append(f"agent 瓒呮椂 {elapsed:.0f}s")
            state["status"] = "timeout"
            break

        # 妫€鏌ュ伐鍏疯皟鐢ㄦ鏁帮紙v4: 杞檺鍒跺凡鍒犻櫎锛屼粎淇濈暀纭檺鍒舵鏌ワ級
        # 纭檺鍒舵鏌?- 瓒呰繃 1000 娆″伐鍏疯皟鐢ㄧ洿鎺ョ粨鏉燂紙鍏滃簳淇濇姢锛?        if tool_calls_count >= _HARD_TOOL_LIMIT:
            logger.warning("[agent_loop] 宸ュ叿璋冪敤杈惧埌纭檺鍒?%d锛屽己鍒剁粨鏉熷苟鐢熸垚鍏滃簳鎶ュ憡", tool_calls_count)
            state["final_report"] = _generate_fallback_report(query, all_findings, errors)
            state["confidence"] = 0.4
            state["coverage"] = f"宸ュ叿璋冪敤杈惧埌纭檺鍒?{tool_calls_count}锛堝厹搴曟姤鍛婏紝{len(all_findings)} 鏉′俊鎭級"
            state["status"] = "done"
            state["phase"] = "done"
            state["progress"] = 100
            if progress_callback:
                progress_callback("done", 100, f"鎼滅储瀹屾垚锛堢‖闄愬埗瑙﹀彂锛寋len(all_findings)} 鏉′俊鎭級")
            break

        # v4: 鍒犻櫎杞檺鍒讹紝璁?LLM 鑷敱鍐冲畾鎼滅储娣卞害
        # 浠呭湪鎺ヨ繎纭檺鍒讹紙900娆★級鏃舵彁绀?LLM 鍑嗗缁撴潫
        if tool_calls_count >= _HARD_TOOL_LIMIT - 100 and turn > 0:
            near_hard_limit_prompt = (
                f"\n\n鈿狅笍 娉ㄦ剰锛氫綘宸茶皟鐢?{tool_calls_count} 娆″伐鍏凤紝鎺ヨ繎纭檺鍒?{_HARD_TOOL_LIMIT}銆?
                "璇峰敖蹇皟鐢?finish_search 宸ュ叿缁撴潫鎼滅储骞舵彁浜ゅ畬鏁存姤鍛娿€?
            )
        else:
            near_hard_limit_prompt = ""

        state["turn"] = turn + 1
        state["phase"] = "searcher"
        # 杩涘害锛氬墠 80% 鐢ㄤ簬鎼滅储锛屽悗 20% 鐢ㄤ簬鎶ュ憡
        progress = min(80, 10 + turn * 2)  # v4: turn*5鈫抰urn*2锛屽洜涓鸿疆鏁板鍒?100
        if progress_callback:
            progress_callback("searcher", progress,
                              f"绗?{turn + 1} 杞悳绱紙宸茶皟鐢?{tool_calls_count} 娆″伐鍏凤級")

        try:
            # v4: 浠呭湪鎺ヨ繎纭檺鍒舵椂娉ㄥ叆鎻愮ず
            if near_hard_limit_prompt:
                messages.append({"role": "user", "content": near_hard_limit_prompt})

            # 璋冪敤 LLM
            content, tool_calls, finish_reason = _call_llm_with_tools(messages, ALL_TOOLS)

            # 娣诲姞 assistant 娑堟伅
            assistant_msg = {"role": "assistant", "content": content or ""}
            if tool_calls:
                assistant_msg["tool_calls"] = [
                    {
                        "id": tc["id"],
                        "type": "function",
                        "function": {
                            "name": tc["name"],
                            "arguments": tc["arguments"],
                        }
                    }
                    for tc in tool_calls
                ]
            messages.append(assistant_msg)

            # 2026-07-25 v3: 澶勭悊 max_tokens 鎴柇锛坒inish_reason="length"锛?            # 褰?LLM 鍥?max_tokens 琚埅鏂笖鏃?tool_calls 鏃讹紝鍙兘鏄細
            # 1. LLM 鍦ㄧ敓鎴愰暱鏂囨湰鎶ュ憡锛堣鎴柇锛?            # 2. LLM 鍦ㄨ皟鐢?finish_search 浣嗗弬鏁板お闀胯鎴柇
            # 澶勭悊绛栫暐锛堟笎杩涘紡锛夛細
            # - 绗?1 娆℃埅鏂細鎻愮ず LLM 鐢ㄧ煭鎶ュ憡璋冪敤 finish_search
            # - 绗?2 娆℃埅鏂細鏇村己鍔涙彁绀猴紝寮鸿皟鎶ュ憡瑕佺畝鐭?            # - 绗?3 娆℃埅鏂細寮哄埗 tool_choice=finish_search锛堜粎璋冪敤 finish_search锛?            # - 绗?4 娆℃埅鏂細鏀惧純锛岀敤鍏滃簳鎶ュ憡
            if finish_reason == "length" and not tool_calls:
                length_truncation_count = state.get("length_truncation_count", 0) + 1
                state["length_truncation_count"] = length_truncation_count
                logger.warning("[agent_loop] LLM 杈撳嚭琚埅鏂?(finish_reason=length, 绗?%d 娆?, 鎻愮ず璋冪敤 finish_search",
                               length_truncation_count)

                if length_truncation_count >= 4:
                    # 鏀惧純锛岀敤鍏滃簳鎶ュ憡
                    logger.warning("[agent_loop] 鎴柇 %d 娆★紝鏀惧純 LLM 鐢熸垚锛屼娇鐢ㄥ厹搴曟姤鍛?, length_truncation_count)
                    state["final_report"] = _generate_fallback_report(query, all_findings, errors)
                    state["confidence"] = 0.4
                    state["coverage"] = f"LLM 杩炵画鎴柇 {length_truncation_count} 娆★紝浣跨敤鍏滃簳鎶ュ憡锛坽len(all_findings)} 鏉′俊鎭級"
                    state["status"] = "done"
                    state["phase"] = "done"
                    state["progress"] = 100
                    if progress_callback:
                        progress_callback("done", 100, f"鎼滅储瀹屾垚锛堝厹搴曟姤鍛婏紝{len(all_findings)} 鏉′俊鎭級")
                    break

                if length_truncation_count >= 3:
                    # 绗?3 娆★細寮哄埗 tool_choice=finish_search
                    logger.warning("[agent_loop] 绗?3 娆℃埅鏂紝寮哄埗璋冪敤 finish_search")
                    try:
                        forced_content, forced_tool_calls, forced_fr = _call_llm_with_tools(
                            messages, [_FINISH_SEARCH_TOOL], temperature=0.1
                        )
                        if forced_tool_calls:
                            for ftc in forced_tool_calls:
                                if ftc["name"] == "finish_search":
                                    try:
                                        f_args = json.loads(ftc["arguments"]) if ftc["arguments"] else {}
                                    except json.JSONDecodeError:
                                        f_args = {}
                                    f_report = f_args.get("report", "")
                                    if not f_report:
                                        # 濡傛灉杩樻槸娌℃湁 report锛岀敤鍏滃簳
                                        f_report = _generate_fallback_report(query, all_findings, errors)
                                    state["final_report"] = f_report
                                    state["confidence"] = f_args.get("confidence", 0.6)
                                    state["coverage"] = f_args.get("coverage", "寮哄埗 finish_search")
                                    state["status"] = "done"
                                    state["phase"] = "done"
                                    state["progress"] = 100
                                    if progress_callback:
                                        progress_callback("done", 100, "鎼滅储瀹屾垚锛堝己鍒?finish_search锛?)
                                    break
                    except Exception as e:
                        logger.error("[agent_loop] 寮哄埗 finish_search 澶辫触: %s", str(e)[:200])
                    # 濡傛灉寮哄埗璋冪敤涔熷け璐ワ紝缁х画鍒颁笅涓€杞?
                # 绗?1-2 娆★細娓愯繘寮忔彁绀?                if length_truncation_count == 1:
                    prompt_msg = (
                        "浣犵殑涓婁竴娆″洖澶嶈 max_tokens 鎴柇銆?
                        "璇风珛鍗宠皟鐢?finish_search 宸ュ叿鎻愪氦鎶ュ憡銆?
                        "**閲嶈锛氭姤鍛婅绠€鐭紙涓嶈秴杩?2000 瀛楃锛?*锛屽彧鍖呭惈鍏抽敭鍙戠幇锛?
                        "涓嶈鍐欓暱绡囧ぇ璁恒€傜洿鎺ヨ皟鐢?finish_search(report='绠€鐭姤鍛?, confidence=0.6)銆?
                    )
                else:
                    prompt_msg = (
                        "浣犲啀娆¤鎴柇浜嗭紒璇风珛鍗宠皟鐢?finish_search锛屾姤鍛婂繀椤婚潪甯哥畝鐭紙涓嶈秴杩?1000 瀛楃锛夈€?
                        "鍙啓鏈€鍏抽敭鐨?5 鏉″彂鐜帮紝鏍煎紡锛歕n"
                        "1. 鍙戠幇1\n2. 鍙戠幇2\n3. 鍙戠幇3\n4. 鍙戠幇4\n5. 鍙戠幇5\n"
                        "璋冪敤 finish_search(report='涓婅堪绠€鐭唴瀹?, confidence=0.5) 绔嬪嵆缁撴潫銆?
                    )

                messages.append({
                    "role": "user",
                    "content": prompt_msg,
                })
                # 璺宠繃鏈疆鍚庣画澶勭悊锛岃繘鍏ヤ笅涓€杞 LLM 璋冪敤 finish_search
                state["tool_calls_count"] = tool_calls_count
                state["tools_used"] = tools_used
                state["all_findings"] = all_findings
                state["all_sources"] = all_sources
                state["messages"] = messages
                continue

            # 濡傛灉鏃?tool_calls锛岃鏄?LLM 鎯崇粨鏉熶絾娌℃湁璋冪敤 finish_search
            if not tool_calls:
                logger.info("[agent_loop] LLM 鏃?tool_calls锛岀粨鏉熸悳绱?)
                # 2026-07-25 v2: 濡傛灉 content 鍏呭垎闀匡紙>100 瀛楃锛夛紝浣滀负鎶ュ憡锛?                # 鍚﹀垯鐢?findings 鐢熸垚鍏滃簳鎶ュ憡
                if content and len(content.strip()) > 100:
                    state["final_report"] = content
                    state["confidence"] = 0.6
                    state["coverage"] = "LLM 涓诲姩缁撴潫锛堢敓鎴愪簡鏂囨湰鎶ュ憡锛?
                else:
                    # content 杩囩煭锛岀敤 all_findings 鐢熸垚鍏滃簳鎶ュ憡
                    logger.info("[agent_loop] LLM content 杩囩煭 (%d 瀛楃)锛岀敤 %d 鏉?findings 鐢熸垚鍏滃簳鎶ュ憡",
                                len(content) if content else 0, len(all_findings))
                    state["final_report"] = _generate_fallback_report(query, all_findings, errors)
                    state["confidence"] = 0.5
                    state["coverage"] = f"LLM 涓诲姩缁撴潫锛堝厹搴曟姤鍛婏紝{len(all_findings)} 鏉′俊鎭級"
                state["status"] = "done"
                state["phase"] = "done"
                state["progress"] = 100
                if progress_callback:
                    progress_callback("done", 100, "鎼滅储瀹屾垚锛圠LM 涓诲姩缁撴潫锛?)
                break

            # 鎵ц宸ュ叿璋冪敤
            finished = False
            for tc in tool_calls:
                tool_name = tc["name"]
                try:
                    arguments = json.loads(tc["arguments"]) if tc["arguments"] else {}
                except json.JSONDecodeError:
                    arguments = {}

                # 妫€鏌ユ槸鍚﹁皟鐢?finish_search
                if tool_name == "finish_search":
                    report = arguments.get("report", "")
                    confidence = arguments.get("confidence", 0.7)
                    coverage = arguments.get("coverage", "")
                    state["final_report"] = report
                    state["confidence"] = confidence
                    state["coverage"] = coverage
                    state["status"] = "done"
                    state["phase"] = "done"
                    state["progress"] = 100
                    if progress_callback:
                        progress_callback("done", 100, "鎼滅储瀹屾垚锛坒inish_search锛?)
                    finished = True
                    # 娣诲姞宸ュ叿鍝嶅簲
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": _tool_finish_search(**arguments),
                    })
                    break

                # 鎵ц宸ュ叿
                tool_result = _execute_tool(tool_name, arguments)
                tool_calls_count += 1
                if tool_name not in tools_used:
                    tools_used.append(tool_name)

                # 璁板綍鍙戠幇
                try:
                    result_data = json.loads(tool_result)
                    # 2026-07-25 v2: 涓烘瘡鏉?finding 娣诲姞 tool 瀛楁锛屽苟澧炲姞淇濈暀鏁伴噺
                    if result_data.get("results"):
                        for r in result_data["results"][:10]:  # 姣忎釜宸ュ叿淇濈暀鍓?10 鏉?                            if isinstance(r, dict):
                                r.setdefault("tool", tool_name)
                                all_findings.append(r)
                    if result_data.get("breaches"):
                        for b in result_data["breaches"][:5]:
                            if isinstance(b, dict):
                                b.setdefault("tool", tool_name)
                                all_findings.append(b)
                    if result_data.get("sources_tried"):
                        for src in result_data["sources_tried"]:
                            all_sources.add(src.get("source", ""))
                    # 涔熶繚瀛?tool 鍚嶅埌 sources
                    all_sources.add(tool_name)
                except Exception:
                    pass

                # 娣诲姞宸ュ叿鍝嶅簲娑堟伅
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": tool_result,
                })

            if finished:
                break

            # 鏇存柊杩涘害
            state["tool_calls_count"] = tool_calls_count
            state["tools_used"] = tools_used
            state["all_findings"] = all_findings
            state["all_sources"] = all_sources
            state["messages"] = messages

        except Exception as e:
            # 杩炵画寮傚父鏃跺彧璁板綍绠€娲侀敊璇紙绗?1 娆℃墦鍗板畬鏁村爢鏍堬紝鍚庣画鍙畝鐭褰曪級
            error_msg = str(e)[:200]
            error_type = type(e).__name__
            if turn == 0:
                logger.error("[agent_loop] 绗?1 杞紓甯? %s: %s", error_type, error_msg, exc_info=True)
            else:
                logger.error("[agent_loop] 绗?%d 杞紓甯? %s: %s", turn + 1, error_type, error_msg)
            errors.append(f"绗?{turn + 1} 杞紓甯?({error_type}): {error_msg}")
            # 閲嶈瘯鏈哄埗锛氱瓑寰?2 绉掑悗缁х画涓嬩竴杞?            time.sleep(2)
            # 濡傛灉杩炵画 3 杞紓甯革紝寮哄埗缁撴潫
            if len(errors) >= 3:
                logger.error("[agent_loop] 杩炵画 3 娆″紓甯革紝寮哄埗缁撴潫")
                state["status"] = "error"
                state["errors"] = errors
                break
            continue

    # 濡傛灉寰幆缁撴潫浣嗘湭瀹屾垚锛岀敓鎴愭姤鍛?    if state.get("status") != "done":
        state["status"] = "incomplete"
        state["phase"] = "writer"
        # 浣跨敤宸叉敹闆嗙殑淇℃伅鐢熸垚鎶ュ憡
        if all_findings:
            state["final_report"] = _generate_fallback_report(query, all_findings, errors)
            state["confidence"] = 0.4
            state["coverage"] = f"宸叉悳绱?{len(tools_used)} 涓伐鍏凤紝鏀堕泦 {len(all_findings)} 鏉′俊鎭?
        else:
            state["final_report"] = f"璋冩煡澶辫触锛歿', '.join(errors)}"
            state["confidence"] = 0.0
            state["coverage"] = "鏃犳湁鏁堢粨鏋?

    state["messages"] = messages
    state["tool_calls_count"] = tool_calls_count
    state["tools_used"] = tools_used
    state["all_findings"] = all_findings
    state["all_sources"] = all_sources
    state["errors"] = errors

    elapsed = time.time() - start_time
    logger.info(
        "[agent_loop] 瀹屾垚: status=%s, turns=%d, tool_calls=%d, findings=%d, 鑰楁椂=%.1fs",
        state.get("status"), state.get("turn", 0), tool_calls_count,
        len(all_findings), elapsed,
    )

    return state


def _generate_fallback_report(query: str, findings: List[Dict], errors: List[str]) -> str:
    """鐢熸垚鍏滃簳鎶ュ憡锛堝綋 LLM 鏈皟鐢?finish_search 鏃讹級銆?
    2026-07-25 v2: 澧炲己鎶ュ憡缁撴瀯锛屽寘鍚墍鏈?findings锛堟寜鏉ユ簮鍒嗙粍锛夛紝骞舵寜宸ュ叿鍒嗙被銆?    """
    # 鎸夊伐鍏锋潵婧愬垎缁?    by_tool: Dict[str, List[Dict]] = {}
    for f in findings:
        # 浠?finding 涓彁鍙栧伐鍏峰悕锛堝鏈夛級
        tool = f.get("tool", "unknown") if isinstance(f, dict) else "unknown"
        by_tool.setdefault(tool, []).append(f)

    report = f"""# 璋冩煡鎶ュ憡锛歿query}

## 姒傝堪
- **璋冩煡鏂规硶**锛歋ENTINEL-OSINT AI Agent 鑷姩璋冩煡
- **鏁版嵁鏉ユ簮**锛歿len(by_tool)} 绫诲伐鍏凤紝鍏辨敹闆?{len(findings)} 鏉′俊鎭?- **鐢熸垚鏂瑰紡**锛氬厹搴曟姤鍛婏紙LLM 鏈皟鐢?finish_search锛岃嚜鍔ㄦ眹鎬伙級

## 鍏抽敭鍙戠幇锛堝叡 {len(findings)} 鏉★紝鎸夊伐鍏峰垎绫伙級
"""
    # 鎸夊伐鍏风被鍒睍绀?    for tool, items in by_tool.items():
        report += f"\n### {tool}锛坽len(items)} 鏉★級\n\n"
        for i, finding in enumerate(items[:30], 1):  # 姣忕被鏈€澶?30 鏉?            if not isinstance(finding, dict):
                continue
            title = finding.get("title", "") or finding.get("url", "") or "鏃犳爣棰?
            url = finding.get("url", "")
            content = finding.get("content", "")[:300] if finding.get("content") else ""
            report += f"{i}. **{title}**\n"
            if url:
                report += f"   - URL: {url}\n"
            if content:
                report += f"   - 鎽樿: {content}\n"

    if errors:
        report += f"\n## 閿欒鏃ュ織锛堝叡 {len(errors)} 鏉★級\n"
        for err in errors[:10]:
            report += f"- {err}\n"

    report += f"""

## 鍙俊搴﹁瘎绾?- 淇℃伅鍙俊搴︼細涓紙鍏滃簳鎶ュ憡锛屾湭缁忚繃 LLM 娣卞害鍒嗘瀽锛?- 鏁版嵁宸叉寜鏉ユ簮鍒嗙被锛屽缓璁汉宸ュ鏍稿叧閿俊鎭?
## 澶囨敞
- 璋冩煡杩囩▼涓?LLM 鏈皟鐢?finish_search锛屾姤鍛婄敱绯荤粺鑷姩鐢熸垚
- 鎵€鏈夊師濮嬫暟鎹凡淇濆瓨锛屽彲閲嶆柊鍒嗘瀽浠ヨ幏鍙栨洿娣卞叆鐨勬儏鎶?"""
    return report


# ============================================================================
# LangGraph 鑺傜偣瀹氫箟
# ============================================================================

def _planner_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """瑙勫垝鑺傜偣锛氬垵濮嬪寲鐘舵€侊紙瀹為檯瑙勫垝鐢?LLM 鍦?searcher 鑺傜偣瀹屾垚锛夈€?""
    logger.info("[planner] 鍒濆鍖栬皟鏌? query=%s", state.get("query"))
    state["phase"] = "planner"
    state["progress"] = 5
    return state


def _searcher_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """鎼滅储鑺傜偣锛欰I Agent 宸ュ叿璋冪敤寰幆銆?""
    query = state.get("query", "")
    logger.info("[searcher] 寮€濮?AI Agent 鎼滅储: query=%s", query)
    state["phase"] = "searcher"
    state["progress"] = 10

    # 璋冪敤 agent loop
    state = _agent_search_loop(query, state)

    return state


def _reviewer_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """瀹℃煡鑺傜偣锛氳瘎浼版悳绱㈢粨鏋滃厖鍒嗘€э紙瀹為檯瀹℃煡鐢?LLM 鍦?agent loop 涓畬鎴愶級銆?""
    logger.info("[reviewer] 璇勪及鎼滅储缁撴灉")
    state["phase"] = "reviewer"
    state["progress"] = 90
    return state


def _writer_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """鎶ュ憡鐢熸垚鑺傜偣锛堝疄闄呮姤鍛婄敱 LLM 鍦?agent loop 涓€氳繃 finish_search 鐢熸垚锛夈€?""
    logger.info("[writer] 鐢熸垚鏈€缁堟姤鍛?)
    state["phase"] = "writer"
    state["progress"] = 95
    return state


def _should_continue(state: Dict[str, Any]) -> str:
    """鏉′欢杈癸細鍒ゆ柇鏄惁缁х画鎼滅储銆?""
    if state.get("status") == "done":
        return "writer"
    if state.get("status") in ("error", "timeout", "tool_limit", "incomplete"):
        return "writer"
    return "reviewer"


def _build_langgraph():
    """鏋勫缓 LangGraph 宸ヤ綔娴併€?""
    if not _HAS_LANGGRAPH:
        raise ImportError("langgraph 鏈畨瑁咃紝鏃犳硶鏋勫缓宸ヤ綔娴?)

    workflow = StateGraph(dict)

    # 娣诲姞鑺傜偣
    workflow.add_node("planner", _planner_node)
    workflow.add_node("searcher", _searcher_node)
    workflow.add_node("reviewer", _reviewer_node)
    workflow.add_node("writer", _writer_node)

    # 娣诲姞杈?    workflow.set_entry_point("planner")
    workflow.add_edge("planner", "searcher")
    workflow.add_conditional_edges(
        "searcher",
        _should_continue,
        {
            "reviewer": "reviewer",
            "writer": "writer",
        },
    )
    workflow.add_edge("reviewer", "searcher")  # 瀹℃煡鍚庣户缁悳绱紙鑷垜浼樺寲锛?    workflow.add_edge("writer", END)

    # 缂栬瘧锛堝甫 checkpoint锛?    checkpointer = None
    if MemorySaver:
        checkpointer = MemorySaver()
        logger.info("[langgraph] 浣跨敤 MemorySaver checkpoint")

    compiled = workflow.compile(checkpointer=checkpointer)
    logger.info("[langgraph] 宸ヤ綔娴佺紪璇戝畬鎴?)
    return compiled


# ============================================================================
# 涓诲叆鍙ｏ細鎵ц AI Agent 鎼滅储
# ============================================================================

def search_with_ai_agent(
    query: str,
    case_id: str = "",
    inv_id: str = "",
    progress_callback=None,
    use_langgraph: bool = True,
) -> Dict[str, Any]:
    """浣跨敤 AI Agent 杩涜娣卞害鎼滅储銆?
    Args:
        query: 鐢ㄦ埛鏌ヨ
        case_id: 妗堜欢 ID锛堝彲閫夛級
        inv_id: 璋冩煡 ID锛堝彲閫夛級
        progress_callback: 杩涘害鍥炶皟 (phase, progress, message) -> None
        use_langgraph: 鏄惁浣跨敤 LangGraph 缂栨帓锛圱rue 浣跨敤锛孎alse 鐩存帴璋冪敤 agent loop锛?
    Returns:
        Dict: {
            "final_report": str,
            "confidence": float,
            "coverage": str,
            "tool_calls_count": int,
            "tools_used": List[str],
            "findings_count": int,
            "errors": List[str],
            "status": str,
            "elapsed": float,
        }
    """
    start_time = time.time()
    logger.info("[search] AI Agent 鎼滅储寮€濮? query=%s", query)

    # 鍒濆鍖栫姸鎬?    state = _initial_state(query, case_id, inv_id)

    try:
        if use_langgraph and _HAS_LANGGRAPH:
            # 浣跨敤 LangGraph 缂栨帓
            try:
                app = _build_langgraph()
                # LangGraph 璋冪敤
                thread_id = inv_id or f"thread-{uuid.uuid4().hex[:8]}"
                config = {"configurable": {"thread_id": thread_id}}

                for event in app.stream(state, config=config, stream_mode="values"):
                    # 鏇存柊鐘舵€?                    state.update(event)
                    if progress_callback and "phase" in event:
                        progress_callback(
                            event.get("phase", ""),
                            event.get("progress", 0),
                            f"LangGraph: {event.get('phase', '')}",
                        )

                # 鑾峰彇鏈€缁堢姸鎬?                final_state = app.get_state(config)
                if final_state and final_state.values:
                    state.update(final_state.values)

            except Exception as e:
                logger.error("[search] LangGraph 鎵ц澶辫触锛屽洖閫€鍒扮洿鎺ヨ皟鐢? %s", e)
                state["errors"].append(f"LangGraph 寮傚父: {str(e)[:200]}")
                # 鍥為€€鍒扮洿鎺ヨ皟鐢?agent loop
                state = _agent_search_loop(query, state, progress_callback)
        else:
            # 鐩存帴璋冪敤 agent loop锛堜笉浣跨敤 LangGraph锛?            if not use_langgraph:
                logger.info("[search] 涓嶄娇鐢?LangGraph锛岀洿鎺ヨ皟鐢?agent loop")
            elif not _HAS_LANGGRAPH:
                logger.warning("[search] LangGraph 鏈畨瑁咃紝浣跨敤鐩存帴璋冪敤")
            state = _agent_search_loop(query, state, progress_callback)

    except Exception as e:
        logger.error("[search] AI Agent 鎼滅储寮傚父: %s", e, exc_info=True)
        state["status"] = "error"
        state["errors"].append(f"鎼滅储寮傚父: {str(e)[:200]}")
        state["final_report"] = f"璋冩煡澶辫触锛歿str(e)}"
        state["confidence"] = 0.0

    elapsed = time.time() - start_time
    state["elapsed"] = elapsed

    logger.info(
        "[search] AI Agent 鎼滅储瀹屾垚: status=%s, confidence=%.2f, tool_calls=%d, findings=%d, 鑰楁椂=%.1fs",
        state.get("status", "unknown"),
        state.get("confidence", 0.0),
        state.get("tool_calls_count", 0),
        len(state.get("all_findings", [])),
        elapsed,
    )

    return {
        "final_report": state.get("final_report", ""),
        "confidence": state.get("confidence", 0.0),
        "coverage": state.get("coverage", ""),
        "tool_calls_count": state.get("tool_calls_count", 0),
        "tools_used": state.get("tools_used", []),
        "findings_count": len(state.get("all_findings", [])),
        "errors": state.get("errors", []),
        "status": state.get("status", "unknown"),
        "elapsed": elapsed,
    }


# ============================================================================
# 妯″潡鑷祴
# ============================================================================

if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO)

    # 鍋ュ悍妫€鏌?    logger.info("=== AI Agent 鎼滅储寮曟搸鑷祴 ===")
    logger.info("langgraph: %s", _HAS_LANGGRAPH)
    logger.info("openai: %s", _HAS_OPENAI)
    logger.info("llm_client: %s", _llm is not None)
    logger.info("osint_tools: %s", _ot is not None)

    # 娴嬭瘯鏌ヨ
    test_query = sys.argv[1] if len(sys.argv) > 1 else "榄忓瓙鍗?涓汉淇℃伅"

    def progress_cb(phase, progress, message):
        logger.info("[PROGRESS] %s %d%% - %s", phase, progress, message)

    result = search_with_ai_agent(test_query, progress_callback=progress_cb)

    print("\n" + "=" * 70)
    print("鎼滅储缁撴灉:")
    print("=" * 70)
    print(f"鐘舵€? {result['status']}")
    print(f"鍙俊搴? {result['confidence']:.2f}")
    print(f"宸ュ叿璋冪敤娆℃暟: {result['tool_calls_count']}")
    print(f"浣跨敤鐨勫伐鍏? {result['tools_used']}")
    print(f"鍙戠幇鏁伴噺: {result['findings_count']}")
    print(f"鑰楁椂: {result['elapsed']:.1f}s")
    print(f"閿欒: {result['errors']}")
    print("\n鎶ュ憡:")
    print(result["final_report"][:3000])
