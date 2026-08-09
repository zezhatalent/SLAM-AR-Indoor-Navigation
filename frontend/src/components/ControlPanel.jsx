import { useState } from 'react';

export default function ControlPanel({
  state,
  mapData,
  onForward,
  onBack,
  onLeft,
  onRight,
  onReset,
  onLoopClosure,
  onNavigate,
  onStop,
  audio,
  setAudio,
  onSpeak,
}) {
  const [dest, setDest] = useState('Library');
  const [step, setStep] = useState(1);
  const nav = state?.navigation;
  const instr = nav?.instruction;
  const pois = mapData ? Object.keys(mapData.pois) : [];

  return (
    <section className="panel">
      <h2>Navigation Control</h2>

      <div className="controls-grid">
        <button onClick={() => onForward(step)} title="Arrow up / W">▲ Forward</button>
        <button onClick={onLeft} title="Arrow left / A">◀ Left</button>
        <button onClick={onRight} title="Arrow right / D">Right ▶</button>
        <button onClick={() => onBack(step)} title="Arrow down / S">▼ Back</button>
      </div>

      <div className="row">
        <label>
          Step (m)
          <select value={step} onChange={(e) => setStep(Number(e.target.value))}>
            <option value={0.5}>0.5 m</option>
            <option value={1}>1 m</option>
            <option value={2}>2 m</option>
            <option value={5}>5 m</option>
          </select>
        </label>
        <label>
          Destination
          <select value={dest} onChange={(e) => setDest(e.target.value)}>
            {pois.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </label>
        <button className="primary" onClick={() => onNavigate(dest)}>
          Navigate
        </button>
      </div>

      <div className="row">
        <button onClick={onStop} disabled={!nav?.active}>
          Stop Nav
        </button>
        <button onClick={onReset}>Reset</button>
        <button onClick={onLoopClosure} title="Simulates a SLAM loop closure: collapses the estimated uncertainty">
          Loop Closure
        </button>
      </div>

      <div className="audio-toggle">
        <label>
          <input type="checkbox" checked={audio} onChange={(e) => setAudio(e.target.checked)} />
          Voice guidance (TTS)
        </label>
      </div>

      {instr && (
        <div className="instruction-card">
          <div className="instruction-text">{instr.text}</div>
          <div className="instruction-meta">
            Instruction {instr.index} · {instr.turn} · {instr.distance} m
          </div>
          {instr.warnings?.length > 0 && (
            <div className="warning">⚠ {instr.warnings.join(' · ')}</div>
          )}
          <button onClick={() => onSpeak(instr.text)}>🔊 Repeat</button>
        </div>
      )}

      <div className="hazard-list">
        <h3>Nearby Hazard Alerts (Module 3)</h3>
        {state?.nearby_hazards?.length ? (
          state.nearby_hazards.map((a, i) => (
            <div key={i} className={`hazard-item ${a.status.toLowerCase()}`}>
              <span className="dot" style={{ background: a.hazard.colour }} />
              <span>
                <b>{a.hazard.type_label}</b> · {a.distance.toFixed(1)} m ·{' '}
                <b>{a.status}</b>
              </span>
            </div>
          ))
        ) : (
          <p className="muted">None detected within range.</p>
        )}
      </div>

      <p className="muted hint">Keyboard: ↑ ↓ ← → to move · Space to stop navigation</p>
    </section>
  );
}
