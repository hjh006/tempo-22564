# 来源与使用范围

- task.md、starter/、answer/ 和各说明文件为此题新写，以 AI 辅助制作。案例和时钟均为离线合成，没有生产轨迹、真实身份或客户的工程资产。
- verify/、check.py 为本题独立评测实现。verify/seed.txt 的 830714 只是复现案例的数字。没有下载素材或纳入外部仓库。
- trial/ 为本题单独 AI 试做的公开答卷、由答卷计算的补丁和评测记录。未引入会话上下文或生成服务的内部推理。
- report.json、retry_timeline.json、evidence/ 和 SHA256SUMS 为执行与校验产物。完整文件指纹以 SHA256SUMS 为准。
- 使用 CPython 3.12 标准库，运行时许可见 https://docs.python.org/3.12/license.html 。sha256sum、patch 和 cmp 为可选的本机复核工具。未分发上述程序或其源代码。

仅在交付方依法拥有且可授予的权利范围内，允许接收方运行、复制、改写加工、用于合规 AI 模型训练及评测。须遵守适用法律、生成服务条款和依赖许可。不得将受限生成输出用于开发与 OpenAI 竞争的模型，参见 https://openai.com/policies/terms-of-use/ 。不授予第三方软件、模型本身或不具备的权利，不作独占或无限制使用承诺。
