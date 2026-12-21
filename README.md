# PetForge · 铸梦奇谭

**给猫随口起个招名，看它在下一场真的用出来。**

PetForge 是一款单人宠物卡牌游戏。你和瞌睡猫走过四场战斗。战间可以创造技能、调整宠物的出牌习惯，把两张牌融合成一次冒险。战斗中的连锁都有记录，回到营地可以追查是哪条规则救了你。

此开发版本提供**本机 Web 试玩**。默认离线，不用账号或模型密钥。规则与数值仍在试玩中调整。

## Windows 快速开始

需要 Python 3.11 和近期版本的 Chrome 或 Edge。在仓库根目录打开 PowerShell。首次安装会下载依赖。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .\services\model-bridge
.\play.cmd
```

以后双击 `play.cmd` 即可启动。服务只监听本机回环地址，浏览器会打开游戏。关闭页面后，在启动窗口按 Ctrl+C 退出服务。要自己打开链接，可在项目根目录运行下面的命令。

```powershell
.\.venv\Scripts\python.exe -X utf8 -I -B -m petforge_bridge.web
```

游戏在 `services/model-bridge/data/player/` 自动保存一个本机档案。服务关闭后可备份整个目录。档案异常时按界面提示恢复，遇到无法确认的镜像版本会保留副本。请勿把个人档案或密钥加入 Git。

## 第一次玩

开场题辞节译自莎士比亚[《仲夏夜之梦》第五幕第一场](https://www.folger.edu/explore/shakespeares-works/a-midsummer-nights-dream/read/5/1/)。首次打开时出现，约 7 秒后自动进入游戏。点击、轻触或按空格、回车、Esc 都能跳过。刷新或在当前页面重开一局，不会重复播放。

1. **看它出招。** 瞌睡猫默认自动行动。空格暂停或继续，数字键 1～4 预览手牌。预览不花能量，选「打出此牌」才会结算。「下一步」只推进一个独立行动。
2. **造一招。** 首战后试试叫「原路退回」，写上「下次受伤反弹一半」。选择模板或手动拼装，先看报价，再花铸料和种子确认。实际损失 8 点生命就反弹 4 点。护盾完全吸收时不会触发。
3. **教猫留一手。** 试试「对手重击时用铁壁」。宠物只按已确认的规则出牌。常驻牌不必等抽取，锁牌和预留能量能避免宠物抢先用掉关键资源。
4. **看一眼战报。** 点击战场数字、状态或战报条目，沿事件往前查。试试让护盾被击破时反伤，再让反伤补盾。有时最好的操作就是别再加盾。
5. **带着发现重来。** 已确认蓝图、教导和发现可以跨局保留。技能有版本，复刻时可选原版。进营地后才能复刻，支付铸料，不消耗新种子。

## 造卡入口

| 入口 | 能做什么 | 费用和资料 |
| --- | --- | --- |
| 灵感模板 | 本机关键词推荐，也可直接选配方 | 无推理，始终可用 |
| 手动拼装 | 组合已解锁的效果、条件与代价 | 无推理，各入口共用校验 |
| 外接助手 | 由支持 MCP 的助手读取本次愿望并交回候选 | 由宿主管理推理与费用 |
| 可选云端 | 在营地配置兼容 Chat Completions 的公开 HTTPS 服务、模型和请求次数上限 | 自备密钥，明确启用并提交愿望才会发送。密钥仅存于服务内存 |

外接助手使用本机 stdio。在宿主里将工作目录设为仓库根，将命令设为本项目虚拟环境中 Python 的绝对路径，参数依次填 `-X`、`utf8`、`-I`、`-B`、`-m`、`petforge_bridge.mcp_server`。与 Web 服务使用同一项目和档案。游戏里先选「外接助手」并提交，再让助手调用 `current_wish`，按 `offer_skill` 的参数结构提交一份候选。助手不能代替玩家确认。

内置云端会发送当次招名、附加想法、邀请与变体信息、可用原语和规则说明。选用可信服务，不要在创意里填写个人资料。请求次数上限不能换算成金额，实际计费由提供商决定。取消后已经发出的请求仍可能收费。战斗结算不调用模型。完整自由语义能力取决于所选模型，离线推荐和教导只支持有限规则。

## 开发与验证

服务、命令行和浏览器共用同一套战斗与存档逻辑。开发时在仓库根目录安装测试依赖，浏览器测试可用已安装的 Chrome 或 Playwright Chromium。

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".\services\model-bridge[test]"
.\.venv\Scripts\python.exe -X utf8 -I -B -m petforge_bridge.cli --seed 22
.\.venv\Scripts\python.exe -X utf8 -I -B -m petforge_bridge.simulate --kind regression --count 100
Set-Location services/model-bridge
..\..\.venv\Scripts\python.exe -X utf8 -I -B -m pytest -q --cov=petforge_bridge
```

命令行三战演示和测试使用隔离档，模拟只计算内存状态。如需手动测试另一个临时档，可以在专用 PowerShell 窗口中先把 `$env:PETFORGE_DATA` 指向新的空目录，启动游戏和外接助手时保持相同设置。关掉这个窗口即可退出该临时环境。

[开发路线图](ROADMAP.md) · [MIT 许可证](LICENSE) · [反馈玩法或招式](https://github.com/2518350LJL/PetForge/issues)
