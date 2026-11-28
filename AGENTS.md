# 在另一台电脑恢复此桌面

用户要复现的是 Fedora 45 上的 Plasma 6 桌面。以 [README.md](README.md) 为操作顺序，以 [原机记录](docs/reference.md) 和 `settings/` 为核对依据。面板的顺序、尺寸及行为由 `layout/panels.js` 定义。

1. 在目标机运行 `python3 restore.py check`、`plasmashell --version` 和 `kscreen-doctor -o`。确认 KDE Plasma 6、普通用户、图形会话类型、主屏和可用模式。其他发行版先把 Fedora 包名映射到相同功能的本地包。
2. 安装 Maple Mono NF CN v7.9，校验 README 中的散列，再用 `fc-match` 确认实际匹配的字体。MacTahoe 两个配套目录、FedoraGlass 明暗主题、Aurorae 主题、活动应用小部件、窗口居中脚本和 Konsole 配色已经在项目里。
3. 查目标版本的 KWin Glass。安装匹配插件后用 `apply --glass`。仅有 KDE 内置特效时用 `apply` 并向用户说明玻璃折射与壁纸自适应的差别。外观写入和回滚在退出桌面后的文字控制台操作。保存各次备份编号。
4. 用 `panels` 预览。根据列出的逻辑尺寸和位置选屏，再用 `panels --apply --screen N`。资材和布局分别安装，Plasma 会给新面板分配自己的 ID。把原机的活动 UUID、屏幕接口名或面板 ID 写进新配置会让布局落错位置。
5. 逐项检查两个面板、窗口三色按钮、字体、托盘、时钟、Konsole 和新窗口初始位置。在 Glass 模式下检查 `isEffectLoaded glass`，并在换一张亮度差异明显的壁纸后查看服务日志。主题允许在 `FedoraGlass-light` 和 `FedoraGlass-dark` 之间切换。
6. 保留目标屏幕的原生分辨率和合适缩放。原机 `eDP-1`、175% 和 XWayland 1.75 都只用于对照。对新的多屏设备，分别验收物理模式与面板位置。已有面板和外观均可使用对应的本地备份回滚。

后续更新此仓库时，只提交经核对的外观键和静态资源。机器记录写设备型号和生效模式即可。个人壁纸、完整家目录、活动历史、剪贴板、钱包、原始 EDID、原始面板配置和回滚备份留在本机。系统信息与设置冲突时，以实际会话读数为准。
