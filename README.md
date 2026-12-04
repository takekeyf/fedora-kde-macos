# Fedora KDE 的 macOS 风格桌面

这套配置取自一台实际运行 Fedora 45、Plasma 6.8.3 和 Wayland 的笔记本。它用两个原生 Plasma 面板形成顶栏和 Dock，用 Aurorae 绘制左侧三色窗口按钮，用 KWin Glass 和一对本地主题让玻璃面板随壁纸明暗变化。

**给新电脑上的 Agent**　先读 [AGENTS.md](AGENTS.md)，再运行 `python3 restore.py check`。本机硬件、面板布局和验收值见[原机记录](docs/reference.md)。

## 1. 在目标电脑准备依赖

目标环境为 KDE Plasma 6、Python 3.12 或更高版本。以下命令适用于使用 DNF 的 Fedora KDE。在目标机上用自己的普通账户克隆仓库。

```sh
git clone https://github.com/takekeyf/fedora-kde-macos.git
cd fedora-kde-macos
python3 restore.py check
```

Fedora KDE 已预装其中许多组件。安装目标系统版本对应的软件包。

```sh
sudo dnf install aurorae plasma-breeze breeze-cursor-theme breeze-gtk-gtk3 breeze-gtk-gtk4 kde-gtk-config kf6-kconfig qt6-qttools libkscreen python3-pillow fontconfig google-noto-sans-mono-cjk-vf-fonts konsole
```

要复现原机壁纸，可在提供这个包的 Fedora 版本安装 `f45-backgrounds-kde`。脚本检查 `/usr/share/wallpapers/F45/metadata.json`，找到后会在恢复面板时把 F45 设为选定屏幕当前活动的壁纸。其他系统可以保留自己的壁纸，自适应服务会采样实际画面。

### 安装原机字体

原机使用 Maple Mono **NF CN v7.9 unhinted**。下列命令下载官方发布包，核对原机实测的 SHA-256，安装字体与许可证。压缩包约 152 MiB，目标目录为当前用户的字体目录。[Maple Mono v7.9](https://github.com/subframe7536/maple-font/releases/tag/v7.9)

```sh
(
  set -eu
  tmpdir=$(mktemp -d)
  trap 'rm -rf -- "$tmpdir"' EXIT
  cd "$tmpdir"
  curl -fL --retry 3 -o maple.zip https://github.com/subframe7536/maple-font/releases/download/v7.9/MapleMono-NF-CN-unhinted.zip
  printf '%s  maple.zip\n' ab88522932cf4015dffeaef6dedc59a22a5fefecdcc6e583d9fcd997da5b7cac | sha256sum -c -
  fontdir="${XDG_DATA_HOME:-$HOME/.local/share}/fonts/MapleMono-NF-CN-v7.9"
  mkdir -p "$fontdir"
  unzip -o -j maple.zip '*.ttf' LICENSE.txt -d "$fontdir"
  fc-cache -f "$fontdir"
)
fc-match -f '%{family} | %{style}\n' 'Maple Mono NF CN'
```

### 选择玻璃效果

原机使用 `ama1470/kwin-effects-glass` COPR 的 `kwin-effects-glass`。在有匹配构建的 Fedora 版本上安装它，然后使用下一步的 `--glass`。系统更新了 KWin 后，也要检查插件是否仍能加载。其他发行版按上游说明安装相应构建。[KWin Glass 安装说明](https://github.com/4v3ngR/kwin-effects-glass#installation)

```sh
sudo dnf copr enable ama1470/kwin-effects-glass
dnf info kwin-effects-glass
sudo dnf install kwin-effects-glass
```

没有合适构建时，下一步运行 `python3 restore.py apply` 即可。这个模式启用 KDE 原生模糊，仍会恢复图标、字体、窗口装饰和两个面板。

## 2. 恢复外观

先保存工作，退出目标账户的图形会话。按 **Ctrl+Alt+F3** 进入文字控制台，用同一账户登录，回到仓库目录执行以下命令。这样 Plasma 和 KWin 会在下次登录时直接载入新设置。

```sh
python3 restore.py apply --glass
```

脚本先打印备份编号，再将主题写入用户数据目录，逐项合并 KDE、GTK 和 Konsole 的外观设置。`--glass` 会为下次图形登录启用用户级的 `wallpaper-glass.path` 与 `wallpaper-glass.timer`。两个模式都会保留目标机的屏幕配置。Konsole 若找不到原机采用的 `/usr/bin/zsh`，会使用目标账户的默认 Shell。

想先查看落盘结果，可以运行 `python3 restore.py --target ./preview-home apply`，在 `preview-home` 里检查 `.config` 和 `.local/share`。预演使用独立目录。

## 3. 在新的 Plasma 会话里恢复顶栏和 Dock

重新登录图形桌面，在终端中进入仓库。第一条命令列出当前屏幕的逻辑尺寸、已有面板和计划创建的小部件。第二条会备份布局并替换选中屏幕的面板。默认选 Plasma 屏幕 0，多屏可在两条命令后都加上 `--screen 1` 等实际编号。

```sh
python3 restore.py panels
python3 restore.py panels --apply
python3 restore.py panels
```

最后一次预览应显示 `"installed": true`。目标屏幕现有面板上的私人固定项如需保留，可先记录，恢复后再固定。布局匹配时，重复执行会跳过重建。

| 位置 | 恢复后的布局 |
| --- | --- |
| 上方 | 34 逻辑像素，铺满宽度。活动应用名、弹性间隔、日期和时钟、弹性间隔、实时网速、系统托盘。↓ 表示下载，↑ 表示上传，读数宽度随文字长度调整 |
| 下方 | 68 逻辑像素，按内容收缩并居中。Fedora 图标的应用启动器和仅图标任务管理器 |
| 两个面板 | 浮动、半透明，和窗口重叠时避让。Dock 长度会随正在运行或固定的应用改变 |

## 4. 验收与回滚

在「系统设置 → 显示与监视器」按目标屏幕选择分辨率、刷新率和缩放。原机的参考值是 **2880 × 1800、120 Hz、175%**。新显示器用自身支持的模式，面板高度按逻辑像素计算。

```sh
kscreen-doctor -o
kreadconfig6 --file kdeglobals --group Icons --key Theme
kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme
systemctl --user is-active wallpaper-glass.path wallpaper-glass.timer
qdbus-qt6 org.kde.KWin /Effects org.kde.kwin.Effects.isEffectLoaded glass
```

图标应为 `MacTahoe-light`，装饰应为 `__aurorae__svg__MacLiquidGlass-light`。使用 Glass 的模式下，两项服务应为 `active`，最后一条应返回 `true`。若为 `false` 且 KWin 报告不支持 Glass，自适应服务会在当前会话加载原生模糊。可用同一条查询命令把 `glass` 换成 `blur` 核对。要恢复折射与边缘光，请升级到与当前 KWin 匹配的 Glass 插件，再重新登录。自适应状态可用 `journalctl --user -u wallpaper-glass.service -n 15` 查看。没有名为 `qdbus-qt6` 的发行版用 `qdbus6` 或 Qt 6 自带的 qdbus。

每次写入前的备份位于 `${XDG_STATE_HOME:-$HOME/.local/state}/fedora-kde-macos/backups/`。要撤销，先退出图形会话，从文字控制台按时间倒序回滚。先恢复面板备份，再恢复外观备份。命令参数用前面打印的实际编号。

```sh
python3 restore.py rollback '替换为面板备份编号'
python3 restore.py rollback '替换为外观备份编号'
```

回滚会把受管文件还原到当时的状态，之后手动改过这些文件的内容也会随之还原。通过 DNF 安装的软件和单独下载的字体由目标系统管理。备份可能含有目标机原先的私人配置，应留在该机。

项目里的图标副本、主题元数据和各组件来源见[资源说明](third-party/README.md)。
