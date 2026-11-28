---
layout: post
title: "科技日报｜Kubernetes Service 分配修复、PodGroup 入队与 AI 芯片需求"
date: 2026-11-28 08:42:00 +0800
categories: [科技日报]
permalink: /daily/2026-11-28/
daily_digest: true
---

本期新闻窗口为北京时间 11 月 27 日 08:42 至 11 月 28 日 08:42。

今天最值得集群运维团队跟踪的是 Kubernetes 的 Service 资源分配修复。上游发现，控制面处理部分存储写入结果时，可能提前释放仍在使用的 ClusterIP 或 NodePort。调度器也合并了另一项一致性修复，让同组等待中的 Pod 批量入队。

## 今日五条精选

### 1. Kubernetes 拟修复 Service 资源重复分配

11 月 27 日提出的修复针对 Service 资源分配器。如果存储写入结果处理与实际持久化状态不一致，分配器可能错误释放仍在使用的资源。上游方案会在写入结果未知时保留分配，交由修复循环回收闲置资源。截至本期，PR 仍开放，受影响版本及回移计划待确认。遇到 Service IP 或端口冲突时，控制面分配记录也值得检查。 [修复 PR](https://github.com/kubernetes/kubernetes/pull/144503) · [原始 Issue](https://github.com/kubernetes/kubernetes/issues/144480)

### 2. Kubernetes Scheduler 合并 PodGroup 批量入队修复

调度器现在将同组等待中的 Pod 一次性加入队列，避免调度循环在部分成员尚未入队时取出该组。修复于 11 月 27 日合并至主干。对依赖成组调度的训练或推理任务而言，这是一个可以跟踪的队列语义变化，正式发布仍需以版本说明为准。 [调度器 PR](https://github.com/kubernetes/kubernetes/pull/144256)

### 3. 东亚出口数据反映 AI 硬件需求

韩国关税厅公布的初值显示，11 月前 20 天出口同比增长 101.5%。路透 11 月 27 日发布的调查给出 96.8% 的全月增幅中位预测。同日，中国台湾主计部门将 2026 年经济增长预测从 11.05% 上调至 13.28%。可以继续跟踪后续实际出口数据，并观察芯片价格与出货量分别贡献了多少增幅。 [韩国关税厅初值](https://m.korea.kr/briefing/pressReleaseView.do?newsId=156790280&pWise=mSub&pWiseSub=C1) · [路透调查](https://www.aol.co.uk/articles/south-korea-november-exports-seen-050012000.html) · [主计部门公告](https://www.dgbas.gov.tw/News_Content.aspx?n=3602&s=236908)

### 4. SAP 表示尚未决定下一步人员调整

彭博援引知情人士称，SAP 在组织调整讨论中考虑削减至少一万个岗位。路透另报道公司正在筹划规模较大的裁员。SAP 发言人表示，公司正评估 AI 对组织与岗位的影响，目前尚未就进一步措施作出决定。 [路透报道](https://live.euronext.com/en/financial-news/software-giant-sap-weighs-major-job-cuts-ai-transforms-sector-sources-say) · [SAP 发言人回应](https://uk.marketscreener.com/news/sap-says-no-decisions-made-on-job-cuts-as-ai-reshapes-landscape-ce7851d9da8cf327)

### 5. 安全团队在五家电商发现支付页面恶意脚本

InfoHawk 于 11 月 27 日披露，研究团队在包括 Samsonite 和 Revolve 在内的五家电商发现与 WebRTC 通信相关的恶意支付页面脚本。涉事脚本已于 11 月 24 日或 25 日移除，实际客户信息受影响的范围尚未确定。对电商团队而言，案例提示应持续核查结账页加载的第三方代码。 [InfoHawk 披露](https://www.infohawk.com/news/2026-11-27-black-friday-webrtc-skimmer)

## Kubernetes 上游跟踪

除前两项外，以下提案截至本期尚未合并。正式版本与安全公告可查看 Kubernetes 官方入口。 [版本发布](https://github.com/kubernetes/kubernetes/releases) · [安全公告](https://github.com/kubernetes/kubernetes/security/advisories)

| 方向 | 变动 |
| --- | --- |
| kubelet DNS | 减少 nameserver 数量超限时的重复告警，仍为草稿。[PR #144506](https://github.com/kubernetes/kubernetes/pull/144506) |
| kubelet 可观测性 | 增加 PLEG relist 请求丢弃指标。[PR #144504](https://github.com/kubernetes/kubernetes/pull/144504) |
| PodGroup 调度 | 独立 Pod 重新入队时保留正在处理的 PodGroup 标记。[PR #144500](https://github.com/kubernetes/kubernetes/pull/144500) |
| 容器运行时兼容性 | 提议推迟移除旧的 cgroup driver 回退逻辑。[PR #144484](https://github.com/kubernetes/kubernetes/pull/144484) |

## AI 与基础科学

斯坦福大学研究者 Venkatesa Chandrasekaran 发布一篇关于零测地锥引力量子化的预印本。致谢记载，作者用数月时间与 GPT-6 Astra 反复协作，完成其中多项计算和证明，累计使用约 4 亿 token。论文给出的是四维真空广义相对论的一种量子化方案，后续有待同行评议与独立验证。这个案例记录了一个持续数月的科研推理工作负载，也给出了少见的资源用量披露。 [arXiv 预印本](https://arxiv.org/abs/2611.34924) · [论文全文](https://arxiv.org/html/2611.34924v1)

## Hacker News 首页前十

以下顺序来自北京时间 08:42 的首页快照，榜单随时间变动。

1. **GPT-6.2 Astra 辅助识别匿名历史画册的作者**。历史学家报告称，模型给出作者线索并找到待查档案，研究者随后用日记核对推断。 [原文](https://generativehistory.substack.com/p/gpt-62-astra-solves-a-historical) · [HN 讨论](https://news.ycombinator.com/item?id=50643158)
2. **电商支付页面恶意脚本披露**。黑色星期五前发现的支付安全事件。 [原文](https://www.infohawk.com/news/2026-11-27-black-friday-webrtc-skimmer) · [HN 讨论](https://news.ycombinator.com/item?id=50668145)
3. **Convex Skills 的数据处理引发讨论**。GitHub 用户质疑部分技能的数据发送和脚本执行行为。 [原始 Issue](https://github.com/convex/convex-backend-skill/issues/64) · [HN 讨论](https://news.ycombinator.com/item?id=50669765)
4. **Git 普及前，团队怎样管理代码**。作者回顾共享文件夹和手工合并的开发经历。 [原文](https://frantic.im/git/) · [HN 讨论](https://news.ycombinator.com/item?id=50672142)
5. **9/UX 给 9front 带来经典 Mac 风格桌面**。项目主页提供在浏览器中运行的演示。 [项目主页](https://progrium.github.io/9ux/) · [HN 讨论](https://news.ycombinator.com/item?id=50672008)
6. **雪铁龙液压系统资料合集**。汇集多代车型的液压悬架原理、手册与图解。 [技术资料](https://www.citroenet.org.uk/miscellaneous/hydraulics/hydraulics-1.html) · [HN 讨论](https://news.ycombinator.com/item?id=50662313)
7. **为什么有些司机想要更简单、更便宜的汽车**。讨论低成本、少配置车辆的需求。 [原文](https://slate.com/business/2026/11/dumb-cars-cheap-low-tech.html)
8. **bouncemarket**。玩家用虚拟积分预测弹跳小球落点的实验游戏。 [项目主页](https://bouncemarket.minhanhday.com/) · [HN 讨论](https://news.ycombinator.com/item?id=50667726)
9. **Tabernetes**。尝试将浏览器标签页作为 Kubernetes 节点的实验项目。 [项目主页](https://tabernet.es/) · [HN 讨论](https://news.ycombinator.com/item?id=50672521)
10. **自制 TONE3000 吉他音箱模拟效果器**。一套基于开源 Neural Amp Modeler 和低成本硬件的 DIY 方案。 [原文](https://www.guitarworld.com/gear-pedals/tone3000-daisy-audio-diy-pedal-kit) · [HN 讨论](https://news.ycombinator.com/item?id=50631823)

## GitHub Trending 精选

**OpenSRE** 是面向 CI/CD 可靠性的开源工具。它将失败流水线的日志、仓库上下文与诊断结果放在一起，由开发者审查建议的修复。项目处于公开 Alpha 阶段，适合先在测试仓库评估诊断质量。 [项目仓库](https://github.com/Tracer-Cloud/opensre) · [GitHub Trending](https://github.com/trending)

## 今日观察

两件事值得后续跟踪。Kubernetes 的 Service 修复应看最终合并与回移版本，集群团队才能判断何时采用。历史画册案例则值得看研究者如何验证模型给出的档案线索，这一步让读者可以沿证据复核结论。 [Kubernetes 修复讨论](https://github.com/kubernetes/kubernetes/pull/144503) · [历史研究记录](https://generativehistory.substack.com/p/gpt-62-astra-solves-a-historical)

GPU、推理系统与基础设施动态见 [AI Infra 雷达日报](https://radar.clyi.dev/daily)。
