fluxstyle 0.6;

// FS 0.6: material.*, light.*, camera.* e scene.background.
style scene { scene.background: #0f1724; }
style #geral { y: 1.6; z: 6; rotateX: -14deg; camera.fov: 45deg; camera.near: 0.1; camera.far: 60; }
// A segunda câmera fica pronta; camera.active: true nela troca a vista.
style #detalhe { x: 2; y: 1; z: 2.5; rotateY: 35deg; camera.fov: 30deg; }
style #ceu { light.color: #8899bb; light.intensity: 0.3; }
style #sol { rotateX: -45deg; rotateY: 35deg; light.color: #fff2dd; light.intensity: 0.8; }
style #holofote { x: 1.6; y: 3; rotateX: -90deg; light.color: #4fb3ff; light.intensity: 2; light.range: 8; light.angle: 50deg; }
style #mesa { y: -0.5; scaleX: 16; scaleZ: 16; material.color: #3a4a5c; }
style #cubo { x: -1.2; rotateY: 30deg; rotateX: 12deg; material.color: #d6332b; material.roughness: 0.25; }
style #lampada { x: 0.4; y: -0.15; z: 0.8; scaleX: 0.7; scaleY: 0.7; scaleZ: 0.7; material.color: #403a20; material.emissive: #e0c040; }
style #cone { x: 1.6; material.color: #e8e8e8; material.roughness: 0.2; }
