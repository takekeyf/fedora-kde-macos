# 资源与来源

| 资源 | 来源与版本 |
| --- | --- |
| MacTahoe 图标 | 从原机已安装的 `MacTahoe`、`MacTahoe-light` 打包，保留相对符号链接及各自的 AUTHORS、COPYING。省略了生成缓存和未启用的指针图像。压缩包的 SHA-256 在同目录，许可证 GPL-3.0。[MacTahoe-icon-theme](https://github.com/vinceliuice/MacTahoe-icon-theme) |
| Maple Mono NF CN | v7.9 unhinted，从发布页下载，LICENSE.txt 随字体安装。原机 Regular 字体 SHA-256 为 `8b4f149beaead3eac78ffb84adf31513ebf06fe6dbc6e181ccd9debad3c70f1a`。[官方发布](https://github.com/subframe7536/maple-font/releases/tag/v7.9) |
| KWin Glass | 由目标发行版安装与 KWin 相配的插件。本机 RPM 来自 Fedora COPR `ama1470/kwin-effects-glass`，RPM 标注 GPL-3.0-or-later。[插件上游](https://github.com/4v3ngR/kwin-effects-glass) |
| FedoraGlass、MacLiquidGlass | 本机安装的明暗 Plasma 主题与 Aurorae 标题栏。原 metadata 保存在各资源目录内，分别标记 LGPL 与 GPL。标准许可证文本在 `licenses/` |
| 当前应用名、窗口居中和自适应服务 | 来自原机的 QML 小部件、KWin JavaScript、Python 控制器与 systemd 用户单元。居中脚本元数据标记 GPL-2.0-or-later。控制器增加了 Qt 6 D-Bus 命令名适配，路径单元使用 systemd 用户配置目录 |
| Fedora 壁纸、Breeze、Ocean、Aurorae 引擎 | 使用目标系统的软件包。仓库保留 F45 标识、样式设置和用户侧 GTK 配色资源 |

Plasma 布局脚本按 KDE 的面板 API 创建原生小部件。可查阅 [KDE Plasma Scripting API](https://develop.kde.org/docs/plasma/scripting/api/)。
