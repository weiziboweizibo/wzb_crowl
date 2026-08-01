"""SENTINEL-OSINT Celery Tasks 包

包含 5 个 OSINT CLI 工具的 Celery Task 封装：
    maigret_task   — 用户名枚举
    sherlock_task  — 用户名搜索
    holehe_task    — 邮箱注册平台查询
    harvester_task — 域名信息收集
    tracy_task     — email/phone 联邦 orchestrator
    spiderfoot_task — SpiderFoot API 扫描
    flaresolverr_proxy — Cloudflare 挑战绕过
"""
