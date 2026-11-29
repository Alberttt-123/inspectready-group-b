# Group B：必要截图与简短备份录像

## 报告只保留六组图

这是针对本项目的精简证据方案，不是老师规定的截图数量。每组图对应一个明确要求；相关的两张原始截图可以并排或上下排版，文字必须清楚。截图还需配合实现解释、结果讨论和局限性。

| 图 | 拍什么 | 必须能读清 | 文件名 |
|---|---|---|---|
| 1 容器运行 | SSH：真实 Docker 容器与 health | Profile 镜像、运行状态、端口、ok | 01_docker.png |
| 2 ACR | 三个仓库列表＋Profile 镜像版本小图 | inspectready-profile/dataset/analysis；0.1.0 标签和 digest/更新时间 | 02_acr_repositories.png、02b_acr_tag.png |
| 3 Kubernetes／Helm | SSH：Deployment/Service/Pod、Helm、MySQL/PVC | 三个应用 Ready、release deployed、MySQL Ready、PVC Bound | 03_cluster.png；过长时拆成 03a/03b |
| 4 数据迁移 | SSH：已执行迁移的保存记录 | before/after 一致、verified_rows=1、before_after_match=true | 04_migration.png |
| 5 网页分析 | 上传成功后的 dashboard；上传结果可补小图 | 17000 usable、2866 excluded；20%预算、21.0%对18.7%、AUC 0.522、图表 | 05_dashboard.png；需要时补 05b_upload.png |
| 6 分析报告 | 网页 Analytical report | findings、business meaning、limitations 的关键段落 | 06_report.png |

不另加首页或重复 KPI。Profile 保存和10%/20%预算交互放进录像。Pod 恢复、数据库隔离可在正文引用仓库真实证据，不必再加图。HPA没有执行，不能声称已完成。

图4图注写“已执行 SQLite→MySQL 迁移的保存记录”，不要说是现场重新迁移。图2明确写 Alibaba Cloud ACR，不能写成 Azure。

## 截图步骤

用 Edge/Chrome 打开 http://inspectready.47.111.227.58.sslip.io/ ，关闭无关网页和通知。保留网址栏。Win+Shift+S 框选相关区域，保存PNG到 evidence/screenshots/。不要把整张桌面缩小塞进报告。遮挡密码、Token、私钥、付款和浏览器账号，不修改结果或运行状态。

图2：ACR→镜像仓库→命名空间 albert-ba3073，截三个 inspectready 仓库；再点 Profile→镜像版本，截0.1.0。不要截图访问凭证页。

### 图3、4：服务器终端

本机PowerShell连接（私钥不上传）：

```powershell
ssh -i "$env:USERPROFILE\.ssh\_my-ecs-key.pem" -p 22 root@47.111.227.58
```

进入后，在服务器Linux终端执行。图3：

```bash
export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
kubectl -n inspectready get deploy,svc,pods
/opt/inspectready/bin/helm list -n inspectready
kubectl -n inspectready get statefulset,pvc
```

窗口过长就截两张，不要缩到读不清。不要显示Secret或kubeconfig。

图4：只读历史迁移证据，不重新覆盖资料。

```bash
cd /opt/inspectready
cat evidence/profile-before.json
cat evidence/profile-after.json
cat evidence/profile-migration.json
cat evidence/profile-migration-verified.json
```

### 图1：真实临时容器

服务器先检查端口和同名容器：

```bash
ss -lnt | grep ':18081' || true
docker ps -a --filter name=inspectready-capture
```

仅在端口空闲、同名容器不存在时执行：

```bash
docker run -d --name inspectready-capture --memory=192m --cpus=.3 -e SERVICE=profile -p 127.0.0.1:18081:8000 inspectready-profile:0.1.0
docker ps --filter name=inspectready-capture
for i in $(seq 1 30); do curl -fsS --max-time 3 http://127.0.0.1:18081/health && break; sleep 1; done
```

只有实际看到包含status=ok的JSON后才截成功图；若重试仍失败，先查看docker logs，不要把失败图当成成功。截图后仅清理这个临时容器：

```bash
docker stop inspectready-capture
docker rm inspectready-capture
```

不要停止其他容器，不要删除MySQL/PVC。若镜像不存在或容器同名，不要自行清理其他项目。

## 约2–3分钟备用录像

Win+Shift+R；或开始菜单打开“截图工具”→录制→新建。框选浏览器并保留网址栏，可不配音。先练习一次。

| 建议时间 | 操作 |
|---|---|
| 0:00–0:20 | 显示网址，修改并保存Demo analyst的Profile。 |
| 0:20–0:45 | 上传 data/chicago_restaurants_2023_2025.csv，显示17000条可用记录。 |
| 0:45–1:25 | 选20%并Run analysis，展示KPI和图表；保留真实等待。 |
| 1:25–1:55 | 改10%再次分析，展示结果变化；运算慢则延长录像。 |
| 1:55–2:35 | 展示Analytical report及局限；AUC约0.522，不能声称高精度或已证明商业收益。 |
| 2:35–2:55 | 下载JSON，刷新确认结果保留，结束。 |

保存到 output/backup/GroupB_Platform_Demo.mp4。完整播放，确认文字可读、画面正常、没有秘密。长度只是建议，不要为凑时间隐藏错误。电脑和另一份离线介质各备份一份，课堂前测试离线播放；仍需准备打印slides。

## GitHub源码提交

公开源码：https://github.com/Alberttt-123/inspectready-group-b 。报告引用仓库链接和最终提交commit SHA。报告与录像通过课程指定渠道提交。

公开仓库排除私钥、凭据、运行数据库、课程guideline PDF、成员学号、报告和录像。保留应用、前端、依赖、Dockerfile、Helm、迁移与验证脚本、测试、数据来源和复现说明。

报告实现部分给仓库链接，附录证据索引再给一次，写上提交版本commit SHA。提交前用无痕窗口确认链接能打开，README和部署文件能找到。报告和录像走老师指定渠道，不必上传公开仓库。

微软截图/录屏参考：https://support.microsoft.com/zh-cn/windows/apps/use-snipping-tool-to-capture-screenshots

2026-11-29交付更新：用户已提供九张原始截图；报告选用六组必要证据，并补拍ACR版本页和清晰报告画面。原始截图本机留档，不上传公开GitHub。本次Docker独立重试已真实返回HTTP 200；备用录像尚未录制。
