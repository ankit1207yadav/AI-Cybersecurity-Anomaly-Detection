import React, { useRef, useEffect } from 'react';
import * as THREE from 'three';

const convertLatLonToSphere = (lat, lon, radius) => {
  const phi = (90 - lat) * (Math.PI / 180);
  const theta = (lon + 180) * (Math.PI / 180);

  const x = -(radius * Math.sin(phi) * Math.sin(theta));
  const y = radius * Math.cos(phi);
  const z = radius * Math.sin(phi) * Math.cos(theta);

  return new THREE.Vector3(x, y, z);
};

export default function ThreatGlobe3D({ activeThreat }) {
  const containerRef = useRef(null);

  useEffect(() => {
    if (!containerRef.current) return;

    // 1. Scene Setup
    const width = containerRef.current.clientWidth;
    const height = containerRef.current.clientHeight || 400;
    const scene = new THREE.Scene();

    // 2. Camera Setup
    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
    camera.position.z = 18;

    // 3. Renderer Setup
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    containerRef.current.appendChild(renderer.domElement);

    // 4. Lights
    const ambientLight = new THREE.AmbientLight(0xffffff, 0.4);
    scene.add(ambientLight);

    const dirLight = new THREE.DirectionalLight(0x6366f1, 0.8);
    dirLight.position.set(5, 5, 5);
    scene.add(dirLight);

    // Determine visualizer mode based on current threat
    // If threat action is lateral-related (database_access, admin_panel, etc.) -> RENDER SERVER TOPOLOGY
    // Else -> RENDER GEO EARTH GLOBE
    const isLateralMovement = activeThreat && (
      activeThreat.action === "database_access" || 
      activeThreat.action === "admin_panel" || 
      activeThreat.attack_type === "brute_force" || 
      activeThreat.attack_type === "device_spoofing"
    );

    // Common background starfield
    const starsGeometry = new THREE.BufferGeometry();
    const starsCount = 350;
    const starsPos = new Float32Array(starsCount * 3);
    for (let i = 0; i < starsCount * 3; i++) {
      starsPos[i] = (Math.random() - 0.5) * 50;
    }
    starsGeometry.setAttribute('position', new THREE.BufferAttribute(starsPos, 3));
    const starsMaterial = new THREE.PointsMaterial({
      color: isLateralMovement ? 0xef4444 : 0x6366f1,
      size: 0.1,
      transparent: true,
      opacity: 0.35
    });
    const starField = new THREE.Points(starsGeometry, starsMaterial);
    scene.add(starField);

    // Animation objects
    let rotationObject = new THREE.Group();
    scene.add(rotationObject);

    let travelLine = null;
    let pulseParticle = null;
    let travelFraction = 0;
    let curvePoints = [];

    if (isLateralMovement) {
      // ================== MODE: SERVER NETWORK TOPOLOGY ==================
      // Define 3D positions for server network components
      const servers = [
        { name: "Access Server Gateway", pos: new THREE.Vector3(-4, 2, 0), color: 0x10b981 },
        { name: "Log Ingestion Pipeline", pos: new THREE.Vector3(-1, -2, 1), color: 0x6366f1 },
        { name: "SQL Datastore Server", pos: new THREE.Vector3(2, 2, -1), color: 0xf59e0b },
        { name: "Domain Administrative Controller", pos: new THREE.Vector3(5, -2, 0), color: 0xef4444 }
      ];

      // Draw nodes (glowing wireframe spheres)
      servers.forEach(srv => {
        const nodeGeo = new THREE.SphereGeometry(0.8, 16, 16);
        const nodeMat = new THREE.MeshPhongMaterial({
          color: srv.color,
          wireframe: true,
          transparent: true,
          opacity: 0.6
        });
        const mesh = new THREE.Mesh(nodeGeo, nodeMat);
        mesh.position.copy(srv.pos);
        rotationObject.add(mesh);

        // Core solid center
        const coreGeo = new THREE.SphereGeometry(0.3, 16, 16);
        const coreMat = new THREE.MeshBasicMaterial({ color: srv.color });
        const core = new THREE.Mesh(coreGeo, coreMat);
        core.position.copy(srv.pos);
        rotationObject.add(core);
      });

      // Draw Network links (Access -> Pipeline -> SQL -> Admin)
      const connections = [
        [servers[0].pos, servers[1].pos],
        [servers[1].pos, servers[2].pos],
        [servers[2].pos, servers[3].pos],
        [servers[0].pos, servers[3].pos]  // Malicious bypass route
      ];

      connections.forEach(([p1, p2]) => {
        const points = [p1, p2];
        const lineGeo = new THREE.BufferGeometry().setFromPoints(points);
        const lineMat = new THREE.LineBasicMaterial({
          color: 0x475569,
          transparent: true,
          opacity: 0.5
        });
        const line = new THREE.Line(lineGeo, lineMat);
        rotationObject.add(line);
      });

      // Generate the active lateral movement jump vector
      // e.g. SQL Datastore (2) -> Domain controller (3) or Access Gateway (0) -> Domain controller (3)
      let fromNode = servers[2].pos; // SQL Datastore
      let toNode = servers[3].pos;   // Admin Controller

      if (activeThreat.action === "admin_panel" && activeThreat.attack_type === "brute_force") {
        // Direct credential brute force bypass
        fromNode = servers[0].pos;
        toNode = servers[3].pos;
      }

      // Draw quadratic arc for lateral threat vector jump
      const midPoint = new THREE.Vector3().addVectors(fromNode, toNode).multiplyScalar(0.5);
      midPoint.y += 1.5; // Arch offset
      const curve = new THREE.QuadraticBezierCurve3(fromNode, midPoint, toNode);
      curvePoints = curve.getPoints(50);

      const vectorGeo = new THREE.BufferGeometry().setFromPoints(curvePoints);
      const vectorMat = new THREE.LineBasicMaterial({
        color: 0xef4444,
        transparent: true,
        opacity: 0.9,
        linewidth: 3
      });
      travelLine = new THREE.Line(vectorGeo, vectorMat);
      rotationObject.add(travelLine);

      // Threat pulse traversing
      const pulseGeo = new THREE.SphereGeometry(0.22, 16, 16);
      const pulseMat = new THREE.MeshBasicMaterial({ color: 0xef4444 });
      pulseParticle = new THREE.Mesh(pulseGeo, pulseMat);
      pulseParticle.position.copy(fromNode);
      rotationObject.add(pulseParticle);

    } else {
      // ================== MODE: GEOGRAPHIC EARTH GLOBE ==================
      const globeRadius = 5;
      const globeGeometry = new THREE.SphereGeometry(globeRadius, 32, 32);
      const globeMaterial = new THREE.MeshBasicMaterial({
        color: 0x1e293b,
        wireframe: true,
        transparent: true,
        opacity: 0.15
      });
      const globe = new THREE.Mesh(globeGeometry, globeMaterial);
      rotationObject.add(globe);

      const outlineGeometry = new THREE.SphereGeometry(globeRadius + 0.05, 32, 32);
      const outlineMaterial = new THREE.MeshBasicMaterial({
        color: 0x6366f1,
        wireframe: true,
        transparent: true,
        opacity: 0.05
      });
      const outlineGlobe = new THREE.Mesh(outlineGeometry, outlineMaterial);
      rotationObject.add(outlineGlobe);

      if (activeThreat) {
        const startLat = activeThreat.latitude || 28.6139;
        const startLon = activeThreat.longitude || 77.2090;
        const baseCoords = { lat: 28.6139, lon: 77.2090 }; // Delhi

        const pStart = convertLatLonToSphere(baseCoords.lat, baseCoords.lon, globeRadius);
        const pEnd = convertLatLonToSphere(startLat, startLon, globeRadius);

        // Home green node
        const startGeo = new THREE.SphereGeometry(0.12, 16, 16);
        const startMat = new THREE.MeshBasicMaterial({ color: 0x10b981 });
        const startNode = new THREE.Mesh(startGeo, startMat);
        startNode.position.copy(pStart);
        rotationObject.add(startNode);

        // Foreign red node
        const endGeo = new THREE.SphereGeometry(0.15, 16, 16);
        const endMat = new THREE.MeshBasicMaterial({ color: 0xef4444 });
        const endNode = new THREE.Mesh(endGeo, endMat);
        endNode.position.copy(pEnd);
        rotationObject.add(endNode);

        const isDifferentLoc = pStart.distanceTo(pEnd) > 0.5;
        if (isDifferentLoc) {
          const midPoint = new THREE.Vector3().addVectors(pStart, pEnd).multiplyScalar(0.5);
          const distance = pStart.distanceTo(pEnd);
          midPoint.normalize().multiplyScalar(globeRadius + distance * 0.25);

          const curve = new THREE.QuadraticBezierCurve3(pStart, midPoint, pEnd);
          curvePoints = curve.getPoints(50);

          const lineGeometry = new THREE.BufferGeometry().setFromPoints(curvePoints);
          const lineMaterial = new THREE.LineBasicMaterial({
            color: 0xef4444,
            transparent: true,
            opacity: 0.8
          });
          travelLine = new THREE.Line(lineGeometry, lineMaterial);
          rotationObject.add(travelLine);

          const pulseGeo = new THREE.SphereGeometry(0.15, 8, 8);
          const pulseMat = new THREE.MeshBasicMaterial({ color: 0xf59e0b });
          pulseParticle = new THREE.Mesh(pulseGeo, pulseMat);
          pulseParticle.position.copy(pStart);
          rotationObject.add(pulseParticle);
        }
      }
    }

    // 8. Animation Loop
    let animationFrameId;
    const animate = () => {
      // Rotation
      if (isLateralMovement) {
        // Slow oscillation for topology visibility
        rotationObject.rotation.y = Math.sin(Date.now() * 0.0003) * 0.5;
        rotationObject.rotation.x = Math.cos(Date.now() * 0.0002) * 0.2;
      } else {
        rotationObject.rotation.y += 0.001;
      }
      starField.rotation.y -= 0.0003;

      // Pulse traversal
      if (pulseParticle && curvePoints.length > 0) {
        travelFraction += isLateralMovement ? 0.01 : 0.015;
        if (travelFraction > 1) travelFraction = 0;
        const index = Math.floor(travelFraction * (curvePoints.length - 1));
        pulseParticle.position.copy(curvePoints[index]);
      }

      renderer.render(scene, camera);
      animationFrameId = requestAnimationFrame(animate);
    };

    animate();

    // 9. Resize Handling
    const handleResize = () => {
      if (!containerRef.current) return;
      const w = containerRef.current.clientWidth;
      const h = containerRef.current.clientHeight || 400;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener('resize', handleResize);

    // 10. Clean up
    return () => {
      window.removeEventListener('resize', handleResize);
      cancelAnimationFrame(animationFrameId);
      if (containerRef.current && renderer.domElement) {
        containerRef.current.removeChild(renderer.domElement);
      }
      starsGeometry.dispose();
      starsMaterial.dispose();
      // Dispose rotation group assets
      rotationObject.traverse(child => {
        if (child.geometry) child.geometry.dispose();
        if (child.material) child.material.dispose();
      });
    };
  }, [activeThreat]);

  return (
    <div className="glass" style={{
      position: 'relative',
      borderRadius: '24px',
      border: '1px solid var(--border-color)',
      padding: '24px',
      background: 'rgba(10, 15, 30, 0.55)',
      height: '100%',
      minHeight: '400px',
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'space-between',
      overflow: 'hidden'
    }}>
      <div style={{ zIndex: 2 }}>
        <h3 style={{ fontSize: '1.15rem', color: '#fff', marginBottom: '4px', fontWeight: 700 }}>
          3D Threat Map & Network Topology
        </h3>
        <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
          Tracing geographic credentials and internal lateral movement vectors in real-time.
        </p>
      </div>

      <div ref={containerRef} style={{ width: '100%', height: '320px', flex: 1, zIndex: 1 }} />

      {activeThreat ? (
        <div style={{
          zIndex: 2,
          padding: '12px 16px',
          background: 'rgba(0,0,0,0.4)',
          border: '1px solid rgba(239, 68, 68, 0.2)',
          borderRadius: '12px',
          fontSize: '0.8rem',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center'
        }}>
          <div>
            <span style={{ color: 'var(--danger)', fontWeight: 700 }}>TACTIC: </span>
            <span style={{ color: '#fff', fontWeight: 600 }}>
              {activeThreat.action === "database_access" || activeThreat.action === "admin_panel" 
                ? "Lateral Access Escalation" 
                : activeThreat.attack_type.replace('_', ' ').toUpperCase()}
            </span>
          </div>
          <div style={{ color: 'var(--text-muted)', fontSize: '0.78rem' }}>
            Origin: {activeThreat.ip_address} ({activeThreat.city})
          </div>
        </div>
      ) : (
        <div style={{
          zIndex: 2,
          padding: '12px',
          textAlign: 'center',
          background: 'rgba(0,0,0,0.25)',
          borderRadius: '12px',
          fontSize: '0.8rem',
          color: 'var(--text-muted)'
        }}>
          Monitoring network traffic. Click an anomaly to trace its threat vectors.
        </div>
      )}
    </div>
  );
}
