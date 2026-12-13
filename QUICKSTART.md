# DA 点名助手

本分支使用 monitor.py 启动。上游 douyin_interact.py 仍是原有带货互动程序，运行它会调用另一套逻辑。请先用监控模式检查所选房间。

## 启动

Windows 10/11 安装 Python 3.11 x64 并加入 PATH。解压项目，双击 start.bat。首次自动创建 .venv、安装依赖和 Chromium。可在 Linux 桌面环境运行 bash start.sh，需 python3-venv 及 Playwright 的系统依赖。

| Windows 选项 | Linux 命令 | 效果 |
| --- | --- | --- |
| 1 Monitor only | bash start.sh | 扫码登录，检查关注列表，匹配后打开目标房间 |
| 2 Local speech | bash start.sh --mode listen | 增加本地转写、打印疑似点名，不调用 AI |
| 3 AI preview | bash start.sh --mode preview | 增加在线回复预览，不发送 |
| 4 Auto send | bash start.sh --mode send | 自动用登录账号公开发弹幕，按回车不代表送达 |

第一次运行可直接输入目标。系统每 60 秒读取一次已登录账号关注列表，匹配当前在播记录，看到下播提示后回到监控。请先关注目标主播。一次只监控一个人，关闭浏览器或按 Ctrl+C 退出。

- 输入 @ 加抖音号，或者复制 monitor.example.json 为 monitor.local.json，用文本编辑器把 douyin_id 填成字符串（不加 @）。这个文件已被 Git 忽略。未填则每次启动时询问。
- 直接输入数字表示直播间号，和抖音号不同。也可以输入 https://live.douyin.com/数字 。部分关注列表不返回抖音号，推荐用房间号。
- 输入完整昵称仅限前三种模式。重名会跳过。未登录、接口变化、关注列表不完整、直播间网页改版都可能导致漏检。不会自动选择第一个陌生房间。
- 已安装依赖后可在终端运行 python monitor.py --help 查看选项，需先激活 .venv。

## 先测语音，再测回复

在专用 Chromium 保持直播播放，使用网页视频音轨，无需录麦克风或另装 FFmpeg。仅支持能通过 captureStream 采集声音的直播页。首次语音模式会下载 faster-whisper small（约 480 MB），也可用 --model 指定本地模型目录。默认检测 CUDA，适合配置好 NVIDIA 驱动、CUDA 12 和 cuDNN 9 的设备。失败时尝试 CPU INT8。可指定 --device cpu。首次加载耗时不计入开播检查。

主播叫的是一个名字 DA（念 D、A）。识别 DA、D A、D，A；D 单独出现等 2.5 秒，DA 单独出现等 5 秒。只将可能在直接说话的片段交给模型。不会用“的”“哎”等常见谐音直接触发。语音按停顿切段，连续背景音乐、语速、模型错听、英文缩写可能造成漏判和误判。先听实际转写再调整。CPU 较慢或在线请求较慢时可能丢弃旧音频。

在线模式在终端输入临时密钥（不回显），也可读取 DOTS_API_KEY。请确认有权限处理该直播内容。语音在本地处理，命中的转写片段和风格样例会发给 note3-prev-api.askdiandian.com 的 dots3-note-prev，可能受服务额度、时效及数据政策限制。不要在样例中填写隐私。复制 style.example.txt 为 style.local.txt，改成自己的口头禅和问答示例。程序不会学习未提供的聊天历史。

默认调用间隔至少 15 秒。未命中、AI 拒答、超时、无效结果、输入框有草稿或网页跳转时不发言。启用自动发送前请确认平台与主播允许。登录态在 browser_data 保存，终端会显示转写。不要上传密钥、登录目录或私人配置。

## 测试

安装 requirements-voice.txt 及 Chromium 后运行 python -m unittest -v。测试使用模拟关注列表、浏览器页面和 AI 响应，不需要账号。真实直播需要另行验证。
