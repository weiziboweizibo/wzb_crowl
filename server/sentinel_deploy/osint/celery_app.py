"""Celery 应用配置

Broker: Redis (redis://localhost:6379/0)
Backend: Redis (redis://localhost:6379/1)
全局限速: 80/min（千兆网保命）
Worker 并发: 64（EPYC 96C 吃满）
"""
from celery import Celery

app = Celery(
    'sentinel_osint',
    broker='redis://localhost:6379/0',
    backend='redis://localhost:6379/1',
    include=['tasks']
)

# 全局限速 80/m，千兆网保命
app.conf.task_annotations = {
    'tasks.maigret_task.*': {'rate_limit': '80/m'},
    'tasks.sherlock_task.*': {'rate_limit': '80/m'},
    'tasks.harvester_task.*': {'rate_limit': '80/m'},
    'tasks.spiderfoot_task.*': {'rate_limit': '40/m'},
}
app.conf.worker_prefetch_multiplier = 1  # 防内存堆积
app.conf.worker_concurrency = 64         # 吃 64C
app.conf.task_time_limit = 600           # 单任务 10 分钟超时
app.conf.task_soft_time_limit = 540      # 软超时 9 分钟
app.conf.task_max_retries = 3            # 最大重试 3 次
app.conf.task_default_retry_delay = 30   # 重试间隔 30s
