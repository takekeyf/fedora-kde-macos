#!/usr/bin/env python3
"""Install this Plasma 6 appearance into one user's XDG directories."""
import argparse
import configparser
import contextlib
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime


ROOT = Path(__file__).resolve().parent
PANEL_FILES = ('config/plasma-org.kde.plasma.desktop-appletsrc', 'config/plasmashellrc')
ICON_DIRS = ('MacTahoe', 'MacTahoe-light')
UNITS = ('wallpaper-glass.path', 'wallpaper-glass.timer')
PACKAGE_DIRS = (
    'data/plasma/desktoptheme/FedoraGlass-dark', 'data/plasma/desktoptheme/FedoraGlass-light',
    'data/aurorae/themes/MacLiquidGlass-light', 'data/plasma/plasmoids/local.v06.activeapp',
    'data/kwin/scripts/smart-center-windows', 'data/ksysguard/sensorfaces/local.netspeed.compact',
)


def xdg(key, default):
    value = os.environ.get(key, '')
    return Path(value) if os.path.isabs(value) else Path.home() / default


def directories(target):
    if target:
        base = target.resolve()
        return {'config': base / '.config', 'data': base / '.local/share',
                'bin': base / '.local/bin', 'state': base / '.local/state'}
    return {'config': xdg('XDG_CONFIG_HOME', '.config'), 'data': xdg('XDG_DATA_HOME', '.local/share'),
            'bin': Path.home() / '.local/bin', 'state': xdg('XDG_STATE_HOME', '.local/state')}


def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=60).stdout.strip()


def qdbus():
    for name in ('qdbus-qt6', 'qdbus6', '/usr/lib/qt6/bin/qdbus', '/usr/lib64/qt6/bin/qdbus'):
        found = shutil.which(name)
        if found:
            return found
    raise RuntimeError('需要 Qt 6 的 qdbus。Fedora 包名为 qt6-qttools。')


def glass_plugin():
    for name in ('qtpaths6', 'qtpaths-qt6'):
        if shutil.which(name):
            root = Path(run(name, '--query', 'QT_INSTALL_PLUGINS'))
            path = root / 'kwin/effects/plugins/glass.so'
            if path.is_file():
                return path
    return None


def fixed_assets():
    result = {name: ROOT / 'files' / name for name in PACKAGE_DIRS}
    for path in sorted((ROOT / 'files').rglob('*')):
        name = path.relative_to(ROOT / 'files').as_posix()
        if path.is_file() and not any(name.startswith(d + '/') for d in PACKAGE_DIRS):
            result[name] = path
    return result


def setting_files():
    root = ROOT / 'settings'
    return {'config/' + p.relative_to(root).as_posix(): p for p in sorted(root.rglob('*')) if p.is_file()}


def link_path(unit):
    return 'config/systemd/user/graphical-session.target.wants/' + unit


def destinations():
    return (set(fixed_assets()) | set(setting_files()) | set(PANEL_FILES)
            | {'data/icons/' + name for name in ICON_DIRS} | {link_path(u) for u in UNITS})


def location(dirs, name):
    base, rel = name.split('/', 1)
    return dirs[base] / rel


def copy_entry(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_symlink():
        dst.symlink_to(os.readlink(src))
    elif src.is_dir():
        shutil.copytree(src, dst, symlinks=True)
    else:
        shutil.copy2(src, dst)


def put_entry(src, dst):
    # The old entry stays recoverable until the prepared replacement is in place.
    if src is None and not os.path.lexists(dst):
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.fedora-kde-', dir=dst.parent) as tmp:
        new, old = Path(tmp) / 'new', Path(tmp) / 'old'
        if src is not None:
            copy_entry(src, new)
        if os.path.lexists(dst):
            dst.rename(old)
        try:
            if src is not None:
                new.rename(dst)
        except BaseException:
            if os.path.lexists(old):
                old.rename(dst)
            raise


def state_root(dirs):
    return dirs['state'] / 'fedora-kde-macos'


@contextlib.contextmanager
def locked(dirs):
    folder = state_root(dirs)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (folder / 'restore.lock').open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def snapshot(dirs, names, action):
    base = state_root(dirs) / 'backups'
    base.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix=datetime.now().strftime('%Y%m%d-%H%M%S-') + action + '-', dir=base))
    names = sorted(names)
    present = []
    for name in names:
        path = location(dirs, name)
        if os.path.lexists(path):
            copy_entry(path, root / 'before' / name)
            present.append(name)
    record = {'roots': {k: str(v) for k, v in dirs.items()}, 'entries': names, 'present': present}
    (root / 'backup.json').write_text(json.dumps(record, indent=2))
    print('备份编号', root.name, flush=True)
    return root


def revert(dirs, root, only=None):
    record = json.loads((root / 'backup.json').read_text())
    if record['roots'] != {k: str(v) for k, v in dirs.items()}:
        raise RuntimeError('此备份属于另一套用户目录。请在创建备份时的账户及 XDG 环境下恢复。')
    names = list(record['entries'] if only is None else only)
    if not set(names) <= destinations() or not set(names) <= set(record['entries']):
        raise RuntimeError('备份清单含有当前项目无法识别的目标。')
    present = set(record['present'])
    for name in reversed(names):
        put_entry(root / 'before' / name if name in present else None, location(dirs, name))


def merged_ini(source, current, out, glass):
    # Let KConfig preserve unrelated sections and its own escaping semantics.
    ini = configparser.RawConfigParser(delimiters=('=',))
    ini.optionxform = str
    ini.read(source)
    if source.name == 'kwinrc' and not glass:
        ini['Plugins'].update({'glassEnabled': 'false', 'blurEnabled': 'true'})
    if source.name == 'kdeglobals':
        base = 'plasma/look-and-feel/org.fedoraproject.fedora.desktop/metadata.json'
        search = os.environ.get('XDG_DATA_DIRS') or '/usr/local/share:/usr/share'
        if not any((Path(d) / base).is_file() for d in search.split(':')):
            ini['KDE']['LookAndFeelPackage'] = 'org.kde.breeze.desktop'
    out.parent.mkdir(parents=True, exist_ok=True)
    if current.is_file():
        shutil.copy2(current, out)
    for group in ini.sections():
        groups = [arg for part in group.split('][') for arg in ('--group', part)]
        for key, value in ini.items(group):
            run('kwriteconfig6', '--file', str(out), *groups, '--key', key, value)


def prepare(dirs, temp, glass):
    if not shutil.which('kwriteconfig6'):
        raise RuntimeError('缺少 kwriteconfig6。请先安装 KDE Frameworks 6 的 KConfig 工具。')
    if glass and not glass_plugin():
        raise RuntimeError('未找到当前 Qt 6 插件目录下的 glass.so。请安装匹配的 KWin Glass，或省略 --glass 使用原生模糊。')
    if glass:
        qdbus()
        missing = [name for name in ('kscreen-doctor', 'kreadconfig6', 'plasma-apply-desktoptheme') if not shutil.which(name)]
        if importlib.util.find_spec('PIL') is None:
            missing.append('Python Pillow')
        if missing:
            raise RuntimeError('自适应服务缺少依赖：' + ', '.join(missing))
    result = fixed_assets()
    for name, src in setting_files().items():
        out = temp / name
        merged_ini(src, location(dirs, name), out, glass)
        result[name] = out
    profile_key = 'data/konsole/LiquidGlass-Light.profile'
    if not Path('/usr/bin/zsh').is_file():
        profile = temp / profile_key
        profile.parent.mkdir(parents=True, exist_ok=True)
        text = result[profile_key].read_text().replace('Command=/usr/bin/zsh\n', '')
        profile.write_text(text)
        result[profile_key] = profile
    tarpath = ROOT / 'third-party/mactahoe-icons.tar.xz'
    with tarpath.open('rb') as f:
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    if digest != (ROOT / 'third-party/mactahoe-icons.sha256').read_text().split()[0]:
        raise RuntimeError('MacTahoe 图标归档校验失败。')
    icons = temp / 'icons'
    with tarfile.open(tarpath) as archive:
        archive.extractall(icons, filter='data')
    for name in ICON_DIRS:
        result['data/icons/' + name] = icons / name
    for unit in UNITS:
        key = link_path(unit)
        result[key] = None
        if glass:
            link = temp / key
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to('../' + unit)
            result[key] = link
    return result


def apply(dirs, glass):
    with tempfile.TemporaryDirectory(prefix='fedora-kde-') as td:
        updates = prepare(dirs, Path(td), glass)
        backup = snapshot(dirs, updates, 'appearance')
        completed = []
        try:
            for name, source in updates.items():
                put_entry(source, location(dirs, name))
                completed.append(name)
        except BaseException:
            revert(dirs, backup, completed)
            raise
    print('外观已写入。登录 Plasma 后执行 python3 restore.py panels 预览面板变更。')


def panels(dirs, write, screen):
    call = [qdbus(), 'org.kde.plasmashell', '/PlasmaShell', 'org.kde.PlasmaShell.evaluateScript']
    script = (ROOT / 'layout/panels.js').read_text()
    def evaluate(apply_changes):
        options = {'apply': apply_changes, 'screen': screen, 'wallpaper': Path('/usr/share/wallpapers/F45/metadata.json').is_file()}
        value = run(*call, 'var options = ' + json.dumps(options) + ';\n' + script)
        try:
            return json.loads(value)
        except ValueError as e:
            raise RuntimeError('Plasma 面板脚本返回：' + value[:1000]) from e
    plan = evaluate(False)
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    if not write or plan['installed']:
        return
    backup = snapshot(dirs, PANEL_FILES, 'panels')
    try:
        print(json.dumps(evaluate(True), ensure_ascii=False, indent=2))
    except BaseException:
        print('面板备份', backup.name, '可在退出 Plasma 后回滚。', file=sys.stderr)
        raise


def report(dirs):
    print('配置目录', dirs['config'])
    for label, name in [('配置写入','kwriteconfig6'),('屏幕查询','kscreen-doctor'),('字体查询','fc-match')]:
        print(label, shutil.which(name) or '缺少 ' + name)
    print('KWin Glass', glass_plugin() or '未发现，可使用原生模糊')
    print('F45 壁纸', '已安装' if Path('/usr/share/wallpapers/F45').is_dir() else '可选')
    if shutil.which('fc-match'):
        print('Maple 字体匹配到', run('fc-match', '-f', '%{family} | %{style}', 'Maple Mono NF CN'))
    print('备份位置', state_root(dirs) / 'backups')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', type=Path, help='将文件恢复到独立目录中进行演练')
    sub = parser.add_subparsers(dest='mode')
    sub.add_parser('check', help='读取环境、依赖及备份位置')
    ap = sub.add_parser('apply', help='写入外观与所选特效')
    ap.add_argument('--glass', action='store_true', help='启用第三方 Glass 和壁纸自适应服务')
    pp = sub.add_parser('panels', help='在目标 Plasma 会话中预览当前主屏面板')
    pp.add_argument('--apply', action='store_true', help='备份并替换主屏面板')
    pp.add_argument('--screen', type=int, default=0, help='目标 Plasma 屏幕编号，默认 0')
    rb = sub.add_parser('rollback', help='在退出 Plasma 后恢复指定的备份')
    rb.add_argument('backup', help='命令打印的备份编号')
    args = parser.parse_args()
    dirs = directories(args.target)
    if args.mode in (None, 'check'):
        report(dirs)
        return
    if args.mode == 'panels' and args.target:
        parser.error('panels 只能操作当前用户的 Plasma 会话。')
    if args.mode == 'panels' and not args.apply:
        panels(dirs, False, args.screen)
        return
    with locked(dirs):
        if args.mode == 'apply':
            apply(dirs, args.glass)
        elif args.mode == 'panels':
            panels(dirs, True, args.screen)
        else:
            if not args.backup or Path(args.backup).name != args.backup or args.backup in ('.', '..'):
                parser.error('请指定单个备份编号。')
            revert(dirs, state_root(dirs) / 'backups' / args.backup)
            print('已恢复备份', args.backup)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, tarfile.TarError, subprocess.SubprocessError) as exc:
        print('操作失败', str(exc), getattr(exc, 'stderr', '') or '', file=sys.stderr)
        sys.exit(1)
