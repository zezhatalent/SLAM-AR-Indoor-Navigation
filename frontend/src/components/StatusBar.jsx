export default function StatusBar({ state, room }) {
  const loc = state?.localization;
  const nav = state?.navigation;

  if (!loc) {
    return (
      <section className="panel">
        <h2>System Status</h2>
        <p className="muted">Waiting for backend…</p>
      </section>
    );
  }

  return (
    <section className="panel status-panel">
      <h2>
        System Status <span className="live">LIVE</span>
      </h2>

      <div className="stats-grid">
        <div>
          <span>Position</span>
          <b>
            ({loc.x}, {loc.y}) m
          </b>
        </div>
        <div>
          <span>Heading</span>
          <b>{loc.heading}°</b>
        </div>
        <div>
          <span>Room</span>
          <b>{room}</b>
        </div>
        <div>
          <span>SLAM σ</span>
          <b>±{loc.slam.uncertainty} m</b>
        </div>
        <div>
          <span>Loop closures</span>
          <b>{loc.slam.loop_closures}</b>
        </div>
        <div>
          <span>Travelled</span>
          <b>{loc.travel_distance} m</b>
        </div>
      </div>

      {loc.collision && (
        <div className="badge warn">Wall collision detected — turn to continue</div>
      )}

      {nav?.active && (
        <div className="nav-status" style={{ marginTop: 8 }}>
          <div className="stats-grid">
            <div>
              <span>Destination</span>
              <b>{nav.destination}</b>
            </div>
            <div>
              <span>Progress</span>
              <b>{Math.round((nav.progress || 0) * 100)}%</b>
            </div>
          </div>
          {nav.off_path && (
            <div className="badge danger" style={{ marginTop: 6 }}>
              Off path — re-route suggested
            </div>
          )}
          {nav.arrived && (
            <div className="badge success" style={{ marginTop: 6 }}>
              Arrived at destination!
            </div>
          )}
        </div>
      )}
    </section>
  );
}
