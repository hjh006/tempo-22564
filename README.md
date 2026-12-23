# 归期 · 暂停恢复与绝对退避

一题专家级 Bug Fixing，离线离散事件工作流。若要独立试做，先只给 task.md 和 starter/。其余文件保留给验收方。

## 直接复跑

实测 Linux 6.18.64 x86_64、CPython 3.12.16。仅 Python 3.12 标准库，需要临时目录与包内 runs/ 写权限。无需网络、密钥、额外 Python 包或后台进程。使用原生 Python 目录。未依赖 Harbor 或 Docker。

在解压根目录执行。完整性和字节比对命令可选。

~~~sh
sha256sum -c SHA256SUMS
python3 check.py --all
cmp report.json runs/report.json
cmp retry_timeline.json runs/retry_timeline.json
~~~

全量命令重新创建受测副本并输出汇总。返回 0 且末行为 PASS 表示起始缺陷与八组反例均触发，参考解和存档试做通过全部必要行为，并通过新增回归交叉检测。完整结果在 runs/，包根同名文件为真实采集快照。新结果可覆盖 runs/，不会修改随包快照。初始程序可运行且通过两个旧测试，仅通过 27/78，属于必要的失败对照。

最短定位可执行以下命令。

~~~sh
python3 -c 'import json; print(json.load(open("retry_timeline.json"))["A5"])'
(cd starter && python3 -B replay.py < example.json)
~~~

A5 在 t=2 失败，D=7，暂停跨越 D，t=20 重复恢复。起始版错跑至第 5 次。两份修复都只在 t=20 启动第 2 次，保留原到期 7。X11 以 64 个任务、1000 个动作和 10^12 的终点检查重复重载与大时间跨度。X12 检验未封顶时的四次失败，到期序列为 1、4、9、18，额外留错版本 linear 故意以线性代替指数增长。

## 单独重放提交

每个版本都从一份新 starter 副本出发。下列命令对应 evidence/commands.json 中的 answer、trial 两个相对工作目录，使用未占用的目录名。也可在新副本中用 patch -p1 应用相应补丁。两条途径二选一。

~~~sh
for name in answer trial
do
  cp -R starter "work_$name"
  cp "$name/retries.py" "$name/test_recovery.py" "work_$name/"
  (cd "work_$name" && python3 -B -m unittest discover -v && python3 -B replay.py < example.json)
  python3 check.py --candidate "work_$name"
done
python3 check.py --candidate starter
~~~

最后一条特意用缺陷版，应返回 1。单独评测时，0 表示自动行为检查通过，1 表示未通过，2 表示参数、完整性或修改范围异常。仍须按 RUBRIC.md 做源码审阅，不生成新解的主观分。检查器会执行传入代码，不是安全沙箱，仅用于可信、已审阅的程序。

## 证据索引

- task.md 与 starter/ 规定输入、同刻顺序、约束、replay.py、example.json、原逻辑与旧测。
- answer/ 包含参考文件、测试、fix.patch 和 notes.md。trial/ 包含原样答卷、回归、attempt.patch、response.md、score.md。
- verify/oracle.py 按独立的绝对到期表重建输出，不导入提交逻辑。verify/scenarios.py 和 seed.txt 生成 20 个核心、13 个边界、45 个固定生成场景。verify/controls.py 注入留错版本，verify/api_checks.py 校验输入和状态隔离，verify/proctor.py 在每个新副本中仅接收输入，check.py 负责比较。verify/frozen.json 与 reviews.json 绑定保护文件和审阅记录。
- report.json 保存 inputs、expected 和 variants。每个受测版本的 cmd、exit 是 proctor.py 整批执行的命令和状态，每条 details 含实际对象和首差。cli 单列公开入口结果。candidate_tests_against 是新增测试在其他引擎上的退出码，1 须结合测试源码复核。retry_timeline.json 汇总失败及 D、恢复、预期和各版本实际启动序列。
- evidence/commands.json 记录实际命令、工作目录、起止、退出状态、原始流字节数及摘要。非空流按索引原样保存。RUBRIC.md 和 SOURCES.md 说明阻断与使用边界。SHA256SUMS 列出除自身外全部文件。
