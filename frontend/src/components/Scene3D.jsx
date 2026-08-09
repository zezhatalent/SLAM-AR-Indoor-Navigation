import { Canvas } from '@react-three/fiber';
import { OrbitControls } from 'three-stdlib';
import * as THREE from 'three';
import { useCallback, useEffect, useMemo, useRef } from 'react';

// Grid coordinates (x = east, y = north) map to three.js world (x, z = north).

function buildTiles(mapData) {
  const cells = [];
  const doorSet = new Set(mapData.doors.map((d) => d[0] + ',' + d[1]));
  for (let y = 0; y < mapData.height; y++) {
    for (let x = 0; x < mapData.width; x++) {
      if (mapData.grid[y][x] === 1) continue; // walls are separate boxes
      let color = mapData.corridor[y][x] ? '#93a9b6' : '#d3e0e8';
      if (doorSet.has(x + ',' + y)) color = '#f2c94c';
      cells.push({ x, y, color });
    }
  }
  return cells;
}

// ---------------------------------------------------------------- floor ----
function Floor({ mapData }) {
  const ref = useRef();
  const tiles = useMemo(() => buildTiles(mapData), [mapData]);
  useEffect(() => {
    const mesh = ref.current;
    if (!mesh) return;
    tiles.forEach((t, i) => {
      const m = new THREE.Matrix4().setPosition(t.x + 0.5, 0, t.y + 0.5);
      mesh.setMatrixAt(i, m);
      mesh.setColorAt(i, new THREE.Color(t.color));
    });
    mesh.count = tiles.length;
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  }, [tiles]);
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, Math.max(1, tiles.length)]}>
      <boxGeometry args={[1, 0.1, 1]} />
      <meshStandardMaterial roughness={0.95} />
    </instancedMesh>
  );
}

// ---------------------------------------------------------------- walls ----
function Walls({ mapData }) {
  return (
    <group>
      {mapData.walls.map((w, i) => (
        <mesh key={i} position={[(w[0] + w[2]) / 2, 1.3, (w[1] + w[3]) / 2]}>
          <boxGeometry args={[w[2] - w[0] + 1, 2.6, w[3] - w[1] + 1]} />
          <meshStandardMaterial color="#6b7d90" roughness={0.85} />
        </mesh>
      ))}
    </group>
  );
}

// ------------------------------------------------------------ hazards ------
function HazardZones({ hazards }) {
  return (
    <group>
      {hazards.map((h) => (
        <group key={h.id} position={[h.x, 0, h.y]}>
          <mesh position={[0, 0.3, 0]}>
            <cylinderGeometry args={[h.radius, h.radius, 0.6, 32]} />
            <meshStandardMaterial color={h.colour} transparent opacity={0.5} />
          </mesh>
          <mesh position={[0, 1.5, 0]}>
            <cylinderGeometry args={[h.radius * 0.55, h.radius * 0.55, 2.6, 20]} />
            <meshStandardMaterial color={h.colour} transparent opacity={0.15} />
          </mesh>
        </group>
      ))}
    </group>
  );
}

// ---------------------------------------------------------- user marker ----
function UserMarker({ state }) {
  const loc = state?.localization;
  if (!loc) return null;
  // local +Z points along the heading: rotation = 90deg - heading
  const rotY = THREE.MathUtils.degToRad(90 - loc.heading);
  const ringR = Math.max(0.45, loc.slam.uncertainty * 3.2);
  return (
    <group position={[loc.x, 0, loc.y]}>
      {/* SLAM uncertainty ring */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0]}>
        <ringGeometry args={[ringR * 0.82, ringR, 40]} />
        <meshBasicMaterial color="#66bb6a" transparent opacity={0.3} />
      </mesh>
      <group rotation={[0, rotY, 0]} position={[0, 0.55, 0]}>
        <mesh>
          <capsuleGeometry args={[0.22, 0.4, 6, 12]} />
          <meshStandardMaterial color="#29b6f6" />
        </mesh>
        <mesh position={[0, 0.78, 0]}>
          <sphereGeometry args={[0.17, 16, 16]} />
          <meshStandardMaterial color="#f6c9a0" />
        </mesh>
        <mesh position={[0, 0.05, 0.62]} rotation={[Math.PI / 2, 0, 0]}>
          <coneGeometry args={[0.16, 0.45, 16]} />
          <meshStandardMaterial color="#2e7d32" />
        </mesh>
      </group>
    </group>
  );
}

// ---------------------------------------------------------------- path -----
function PathMarkers({ path }) {
  const ref = useRef();
  useEffect(() => {
    const mesh = ref.current;
    if (!mesh) return;
    path.forEach((p, i) => {
      const m = new THREE.Matrix4().setPosition(p[0] + 0.5, 0.07, p[1] + 0.5);
      mesh.setMatrixAt(i, m);
      mesh.setColorAt(i, new THREE.Color(i === path.length - 1 ? '#ef5350' : '#29b6f6'));
    });
    mesh.count = path.length;
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  }, [path]);
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, Math.max(1, path.length)]}>
      <boxGeometry args={[1, 0.14, 1]} />
      <meshStandardMaterial color="#29b6f6" emissive="#0d47a1" emissiveIntensity={0.5} />
    </instancedMesh>
  );
}

// ------------------------------------------------------------ destination ---
function GoalMarker({ goal }) {
  if (!goal) return null;
  return (
    <group position={[goal[0] + 0.5, 0, goal[1] + 0.5]}>
      <mesh position={[0, 1.1, 0]}>
        <cylinderGeometry args={[0.06, 0.06, 2.2, 8]} />
        <meshStandardMaterial color="#ef5350" />
      </mesh>
      <mesh position={[0, 2.25, 0]}>
        <coneGeometry args={[0.32, 0.55, 4]} />
        <meshStandardMaterial color="#ef5350" />
      </mesh>
    </group>
  );
}

// ------------------------------------------------ field-test trajectories ---
function FieldTrajectories({ fieldTraj }) {
  const ref = useRef();
  const instances = useMemo(() => {
    const arr = [];
    fieldTraj.forEach((t, ti) => {
      const color = ['#fb8c00', '#ffb74d', '#ffe082'][ti % 3];
      t.trajectory.forEach((p) => arr.push({ x: p[0], y: p[1], color }));
    });
    return arr;
  }, [fieldTraj]);
  useEffect(() => {
    const mesh = ref.current;
    if (!mesh) return;
    instances.forEach((p, i) => {
      const m = new THREE.Matrix4().setPosition(p.x, 0.05, p.y);
      mesh.setMatrixAt(i, m);
      mesh.setColorAt(i, new THREE.Color(p.color));
    });
    mesh.count = instances.length;
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  }, [instances]);
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, Math.max(1, instances.length)]}>
      <sphereGeometry args={[0.16, 8, 8]} />
      <meshStandardMaterial transparent opacity={0.9} />
    </instancedMesh>
  );
}

// ------------------------------------------------- click-to-destination -----
function ClickSurface({ mapData, onSelect, onHover }) {
  return (
    <mesh
      rotation={[-Math.PI / 2, 0, 0]}
      position={[mapData.width / 2, 0.02, mapData.height / 2]}
      onClick={(e) => {
        e.stopPropagation();
        const p = e.point;
        onSelect(Math.floor(p.x), Math.floor(p.y));
      }}
      onPointerMove={(e) => {
        const p = e.point;
        onHover(Math.floor(p.x), Math.floor(p.y));
      }}
    >
      <planeGeometry args={[mapData.width, mapData.height]} />
      <meshBasicMaterial transparent opacity={0} depthWrite={false} />
    </mesh>
  );
}

// ----------------------------------------------------------------- scene ----
export default function Scene3D({ mapData, state, fieldTraj, onSelect, onHover }) {
  const hoverRef = useRef(null);
  const nav = state?.navigation;
  const path = nav?.active ? nav.path || [] : [];
  const goal = nav?.active ? nav.goal || null : null;

  const handleHover = useCallback(
    (x, y) => {
      if (!mapData) return;
      const key = x + ',' + y;
      if (hoverRef.current === key) return;
      hoverRef.current = key;
      let room = 'outside';
      for (const r of mapData.rooms) {
        if (x >= r.x0 && x <= r.x1 && y >= r.y0 && y <= r.y1) {
          room = r.name;
          break;
        }
      }
      if (room === 'outside') {
        let best = null;
        let bd = Infinity;
        for (const r of mapData.rooms) {
          const d = (x - (r.x0 + r.x1) / 2) ** 2 + (y - (r.y0 + r.y1) / 2) ** 2;
          if (d < bd) {
            bd = d;
            best = r.name;
          }
        }
        room = best || 'outside';
      }
      onHover([x, y, room]);
    },
    [mapData, onHover],
  );

  const target = useMemo(
    () => new THREE.Vector3(mapData.width / 2, 0, mapData.height / 2),
    [mapData],
  );

  return (
    <div className="scene3d">
      <Canvas camera={{ position: [30, 46, 38], fov: 48, near: 0.1, far: 400 }}>
        <color attach="background" args={['#101a24']} />
        <ambientLight intensity={0.6} />
        <directionalLight position={[30, 45, 20]} intensity={1.1} />
        <directionalLight position={[-25, 30, -20]} intensity={0.35} color="#7fb3ff" />

        <Floor mapData={mapData} />
        <Walls mapData={mapData} />
        <HazardZones hazards={mapData.hazards} />
        <PathMarkers path={path} />
        <GoalMarker goal={goal} />
        <FieldTrajectories fieldTraj={fieldTraj} />
        <UserMarker state={state} />
        <ClickSurface mapData={mapData} onSelect={onSelect} onHover={handleHover} />

        <gridHelper
          args={[mapData.width, mapData.width, '#314b5e', '#1d2f3d']}
          position={[mapData.width / 2, 0.01, mapData.height / 2]}
        />
        <OrbitControls
          makeDefault
          target={target}
          enableDamping
          dampingFactor={0.08}
          maxPolarAngle={Math.PI / 2.15}
          minDistance={5}
          maxDistance={140}
        />
      </Canvas>
    </div>
  );
}
