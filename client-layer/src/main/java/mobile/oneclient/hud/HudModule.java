package mobile.oneclient.hud;

/**
 * Base class for a draggable HUD module (FPS, CPS, Ping, Coords, ...).
 * Position is stored as screen fractions (0..1) so it survives resolution/GUI scale changes.
 */
public abstract class HudModule {
    private final String id;
    private boolean enabled = true;
    private float xFrac;
    private float yFrac;

    protected HudModule(String id, float xFrac, float yFrac) {
        this.id = id;
        this.xFrac = xFrac;
        this.yFrac = yFrac;
    }

    /** Text lines to render this frame. */
    public abstract String[] getLines();

    public String getId() { return id; }
    public boolean isEnabled() { return enabled; }
    public void setEnabled(boolean enabled) { this.enabled = enabled; }

    public int getX(int screenW) { return Math.round(xFrac * screenW); }
    public int getY(int screenH) { return Math.round(yFrac * screenH); }

    public void setPosition(int px, int py, int screenW, int screenH) {
        this.xFrac = Math.max(0f, Math.min(1f, px / (float) screenW));
        this.yFrac = Math.max(0f, Math.min(1f, py / (float) screenH));
    }
}
