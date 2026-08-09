import { useState } from 'react';

export default function FieldTestPanel({ mapData, onRun, results }) {
  const [dest, setDest] = useState('Library');
  const [trials, setTrials] = useState(20);
  const [running, setRunning] = useState(false);
  const pois = mapData ? Object.keys(mapData.pois) : [];

  const run = async () => {
    setRunning(true);
    try {
      await onRun(dest, trials);
    } finally {
      setRunning(false);
    }
  };

  return (
    <section className="panel">
      <h2>Field Testing</h2>
      <p className="muted">
        Module 6 · automated accuracy trials: an agent follows A* guidance with
        SLAM noise.
      </p>

      <div className="row">
        <label>
          Goal
          <select value={dest} onChange={(e) => setDest(e.target.value)}>
            {pois.map((p) => (
              <option key={p}>
                {p}
              </option>
            ))}
          </select>
        </label>
        <label>
          Trials
          <input
            type="number"
            min={1}
            max={200}
            value={trials}
            onChange={(e) => setTrials(Number(e.target.value))}
          />
        </label>
        <button className="primary" onClick={run} disabled={running}>
          {running ? 'Running…' : 'Run Test'}
        </button>
      </div>

      {results && (
        <div className="results">
          <div className="summary">
            Goal: {results.destination} · start ({results.start[0]}, {results.start[1]})
          </div>

          <table>
            <thead>
              <tr>
                <th>SLAM noise</th>
                <th>Success</th>
                <th>Mean err</th>
                <th>Max dev</th>
                <th>Dist ratio</th>
                <th>Hazards</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(results.noise_levels || {}).map(([k, v]) => (
                <tr key={k}>
                  <td>±{k} m</td>
                  <td>{v.success_rate}%</td>
                  <td>{v.mean_final_error} m</td>
                  <td>{v.mean_max_deviation} m</td>
                  <td>{v.mean_distance_ratio}</td>
                  <td>{v.mean_hazard_alerts}</td>
                </tr>
              ))}
            </tbody>
          </table>

          {results.baseline && (
            <div className="baseline">
              Baseline (no path planning, compass-only): success{' '}
              <b>{results.baseline.success_rate}%</b>
              {results.baseline.mean_steps != null && (
                <> · mean {results.baseline.mean_steps} steps</>
              )}
            </div>
          )}

          <p className="muted" style={{ marginTop: 8 }}>
            Sample trajectories are overlaid on the 3D scene and minimap (orange
            spheres).
          </p>
        </div>
      )}
    </section>
  );
}
