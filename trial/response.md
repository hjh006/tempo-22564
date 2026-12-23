# 修复说明

暂停和恢复仅改变令牌集合。旧逻辑重算剩余时间并重复入堆，载入也会重复追加计时器。现在以任务记录的绝对到期为准，JSON 还原后重建堆，出堆前校验等待状态和到期值。同刻动作全部执行后才派发，忽略观察终点以后的动作。时钟跨度不影响循环次数。

新增回归覆盖提前、同刻及逾期恢复，多重暂停与重复重载，取消、耗尽、过期回报，跨任务排序和稀疏时钟。示例恢复后仅在 20 启动第 2 次，保留原到期 7。

## 本次试做

从首次读题到最终复测结束的墙钟区间包含工具等待。以下命令在 `starter` 中执行，保留原始输出。

```text
UTC begin 2026-12-23T13:44:18Z
$ python3 --version
Python 3.12.16
$ python3 -B -m unittest discover -v
test_growth_and_cap (test_basic.Ordinary.test_growth_and_cap) ... ok
test_terminal (test_basic.Ordinary.test_terminal) ... ok
test_backlog_order_and_future_deadline (test_recovery.Recovery.test_backlog_order_and_future_deadline) ... ok
test_cancel_beats_due_and_survives_resume (test_recovery.Recovery.test_cancel_beats_due_and_survives_resume) ... ok
test_limit_one_and_cancel_running_at_zero (test_recovery.Recovery.test_limit_one_and_cancel_running_at_zero) ... ok
test_nested_holds_and_same_tick_repause (test_recovery.Recovery.test_nested_holds_and_same_tick_repause) ... ok
test_pause_at_due_without_reload (test_recovery.Recovery.test_pause_at_due_without_reload) ... ok
test_release_before_at_and_after_due (test_recovery.Recovery.test_release_before_at_and_after_due) ... ok
test_reload_while_waiting_is_transparent (test_recovery.Recovery.test_reload_while_waiting_is_transparent) ... ok
test_stale_reports_exhaustion_and_sparse_clock (test_recovery.Recovery.test_stale_reports_exhaustion_and_sparse_clock) ... ok

----------------------------------------------------------------------
Ran 10 tests in 0.001s

OK
$ python3 -B replay.py < example.json
{"failures": [[2, "build", 1, 7]], "holds": [], "starts": [[0, "build", 1, 0], [20, "build", 2, 7]], "state": {"build": ["running", 2, null]}}
UTC end 2026-12-23T13:45:40Z
```
