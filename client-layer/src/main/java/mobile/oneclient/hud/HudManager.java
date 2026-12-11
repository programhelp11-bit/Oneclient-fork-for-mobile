package mobile.oneclient.hud;

import java.util.ArrayList;
import java.util.List;

/**
 * Holds all HUD modules and handles touch-drag in "edit mode".
 * Rendering is intentionally left to the Fabric HudRenderCallback hook
 * (version-specific, wired once the target Minecraft version is known).
 */
public final class HudManager {
    private final List<HudModule> modules = new ArrayList<>();
    private HudModule dragged;
    private int grabDx, grabDy;
    private boolean editMode;

    public void register(HudModule m) { modules.add(m); }
    public List<HudModule> all() { return modules; }
    public boolean isEditMode() { return editMode; }
    public void setEditMode(boolean on) { editMode = on; dragged = null; }

    /** Call on touch/mouse down. Returns true if a module was grabbed. */
    public boolean onPress(int px, int py, int sw, int sh, int boxW, int boxH) {
        if (!editMode) return false;
        for (int i = modules.size() - 1; i >= 0; i--) {
            HudModule m = modules.get(i);
            int mx = m.getX(sw), my = m.getY(sh);
            if (m.isEnabled() && px >= mx && px <= mx + boxW && py >= my && py <= my + boxH) {
                dragged = m;
                grabDx = px - mx;
                grabDy = py - my;
                return true;
            }
        }
        return false;
    }

    public void onDrag(int px, int py, int sw, int sh) {
        if (dragged != null) dragged.setPosition(px - grabDx, py - grabDy, sw, sh);
    }

    public void onRelease() { dragged = null; }
}
