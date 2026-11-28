/*
 * Smart Centered Initial Window Size for macOS-like KDE Plasma 6 desktop.
 *
 * When a normal resizable application window opens:
 *   - Calculates generous margins so it never touches the top bar or bottom dock.
 *   - Sizes it consistently (~72% screen width, ~80% clear vertical space between bars).
 *   - Centers it cleanly in the visual workspace between the top bar and bottom dock.
 *   - Only applies on initial open; never interferes when the user moves, resizes, or maximizes.
 */

const WIDTH_RATIO = 0.72;
const CLEAR_HEIGHT_RATIO = 0.80;
const DEFAULT_TOP_RESERVE = 46;    // 8px floating gap + 34px top bar + 4px buffer
const DEFAULT_BOTTOM_RESERVE = 80; // 8px floating gap + 68px bottom dock + 4px buffer
const MIN_EDGE_MARGIN = 28;
const INITIAL_GUARD_MS = 450;

const SKIP_CLASSES = [
    "plasmashell",
    "krunner",
    "spectacle",
    "org.kde.spectacle",
    "kcalc",
    "org.kde.kcalc",
    "kcolorchooser",
    "org.kde.polkit-kde-authentication-agent-1",
    "pinentry",
    "pinentry-qt",
    "fcitx",
    "fcitx5",
    "yakuake",
    "xdg-desktop-portal-kde",
    "org.freedesktop.impl.portal.desktop.kde"
];

function shouldManageWindow(w) {
    if (!w || w.deleted) {
        return false;
    }
    if (!w.normalWindow) {
        return false;
    }
    if (w.dialog || w.modal || w.utility || w.splash || w.popupWindow || w.transient || w.specialWindow || w.dock || w.desktopWindow) {
        return false;
    }
    if (w.skipTaskbar || w.fullScreen || !w.resizeable || !w.moveable) {
        return false;
    }
    const cls = (w.resourceClass || "").toLowerCase();
    const name = (w.resourceName || "").toLowerCase();
    for (let i = 0; i < SKIP_CLASSES.length; i++) {
        if (cls === SKIP_CLASSES[i] || name === SKIP_CLASSES[i]) {
            return false;
        }
    }
    return true;
}

function getScreenBounds(w) {
    if (w.output && w.output.geometry && w.output.geometry.width > 0) {
        return w.output.geometry;
    }
    return workspace.clientArea(KWin.FullScreenArea, w);
}

function getDockReserves(w, screen) {
    let topReserve = DEFAULT_TOP_RESERVE;
    let bottomReserve = DEFAULT_BOTTOM_RESERVE;

    const wins = workspace.windowList();
    for (let i = 0; i < wins.length; i++) {
        const d = wins[i];
        if (!d || d.deleted || !d.dock) {
            continue;
        }
        if (w.output && d.output && d.output !== w.output) {
            continue;
        }
        const g = d.frameGeometry;
        if (!g || g.width <= 0 || g.height <= 0) {
            continue;
        }
        // Only inspect panels currently within the screen bounds
        if (g.y >= screen.y && g.y < screen.y + screen.height * 0.25 && g.height < screen.height * 0.2) {
            const needed = (g.y - screen.y) + g.height + 4;
            if (needed > topReserve && needed < screen.height * 0.2) {
                topReserve = needed;
            }
        } else if (g.y + g.height <= screen.y + screen.height + 2 && g.y > screen.y + screen.height * 0.75 && g.height < screen.height * 0.2) {
            const needed = (screen.y + screen.height - g.y) + 4;
            if (needed > bottomReserve && needed < screen.height * 0.25) {
                bottomReserve = needed;
            }
        }
    }
    return { top: topReserve, bottom: bottomReserve };
}

function computeTargetRect(w) {
    const screen = getScreenBounds(w);
    const reserves = getDockReserves(w, screen);

    const safeTop = screen.y + reserves.top;
    const safeBottom = screen.y + screen.height - reserves.bottom;
    const clearH = Math.max(300, safeBottom - safeTop);

    let targetW = Math.round(screen.width * WIDTH_RATIO);
    let targetH = Math.round(clearH * CLEAR_HEIGHT_RATIO);

    // Clamp to window minSize / maxSize if reported
    if (w.minSize) {
        if (w.minSize.width > targetW) {
            targetW = Math.ceil(w.minSize.width);
        }
        if (w.minSize.height > targetH) {
            targetH = Math.ceil(w.minSize.height);
        }
    }
    if (w.maxSize) {
        if (w.maxSize.width > 0 && w.maxSize.width < targetW) {
            targetW = Math.floor(w.maxSize.width);
        }
        if (w.maxSize.height > 0 && w.maxSize.height < targetH) {
            targetH = Math.floor(w.maxSize.height);
        }
    }

    // Ensure window stays inside clear margins whenever minSize allows
    const maxAllowedW = Math.max(400, screen.width - MIN_EDGE_MARGIN * 2);
    const maxAllowedH = Math.max(300, clearH - MIN_EDGE_MARGIN * 2);
    if (!w.minSize || w.minSize.width <= maxAllowedW) {
        targetW = Math.min(targetW, maxAllowedW);
    }
    if (!w.minSize || w.minSize.height <= maxAllowedH) {
        targetH = Math.min(targetH, maxAllowedH);
    }

    let x = screen.x + Math.round((screen.width - targetW) / 2);
    let y = safeTop + Math.round((clearH - targetH) / 2);

    // Gentle cascade only if another visible window sits at the exact same position
    const wins = workspace.windowList();
    for (let step = 0; step < 5; step++) {
        let collision = false;
        for (let i = 0; i < wins.length; i++) {
            const other = wins[i];
            if (!other || other === w || other.deleted || other.minimized || !other.normalWindow) {
                continue;
            }
            const og = other.frameGeometry;
            if (Math.abs(og.x - x) < 16 && Math.abs(og.y - y) < 16) {
                collision = true;
                break;
            }
        }
        if (!collision) {
            break;
        }
        const nextX = x + 26;
        const nextY = y + 22;
        if (nextX + targetW <= screen.x + screen.width - MIN_EDGE_MARGIN &&
            nextY + targetH <= safeBottom - MIN_EDGE_MARGIN) {
            x = nextX;
            y = nextY;
        } else {
            break;
        }
    }

    return { x: x, y: y, width: targetW, height: targetH };
}

function applyInitialGeometry(w) {
    if (!shouldManageWindow(w)) {
        return;
    }
    // Clear stale maximized state if the app opened maximized on launch
    if (typeof w.maximizeMode !== "undefined") {
        const mode = (typeof w.maximizeMode === "function") ? w.maximizeMode() : w.maximizeMode;
        if (mode !== 0 && typeof w.setMaximize === "function") {
            w.setMaximize(false, false);
        }
    }
    const rect = computeTargetRect(w);
    w.frameGeometry = rect;
}

function onWindowAdded(w) {
    if (!shouldManageWindow(w)) {
        return;
    }
    const openedAt = Date.now();
    let corrections = 0;
    let applying = false;

    const tryApply = () => {
        if (applying || !w || w.deleted) {
            return;
        }
        if (w.move || w.resize || w.fullScreen) {
            return;
        }
        if (Date.now() - openedAt > INITIAL_GUARD_MS || corrections >= 3) {
            return;
        }
        applying = true;
        corrections++;
        try {
            applyInitialGeometry(w);
        } finally {
            applying = false;
        }
    };

    tryApply();

    // Some apps restore a saved oversized/maximized geometry slightly after windowAdded
    if (w.frameGeometryChanged) {
        const geoHandler = () => {
            if (applying || !w || w.deleted) {
                return;
            }
            if (Date.now() - openedAt > INITIAL_GUARD_MS || corrections >= 3 || w.move || w.resize) {
                try { w.frameGeometryChanged.disconnect(geoHandler); } catch (e) {}
                return;
            }
            const rect = computeTargetRect(w);
            const g = w.frameGeometry;
            if (Math.abs(g.width - rect.width) > 40 || Math.abs(g.height - rect.height) > 40 ||
                Math.abs(g.x - rect.x) > 40 || Math.abs(g.y - rect.y) > 40) {
                tryApply();
            }
        };
        w.frameGeometryChanged.connect(geoHandler);
    }

    if (w.maximizedChanged) {
        const maxHandler = () => {
            if (applying || !w || w.deleted) {
                return;
            }
            if (Date.now() - openedAt > INITIAL_GUARD_MS || corrections >= 3 || w.move || w.resize) {
                try { w.maximizedChanged.disconnect(maxHandler); } catch (e) {}
                return;
            }
            tryApply();
        };
        w.maximizedChanged.connect(maxHandler);
    }
}

workspace.windowAdded.connect(onWindowAdded);
