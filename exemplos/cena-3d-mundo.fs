fluxstyle 0.6;

// As posições abaixo são onde as peças COMEÇAM: o mundo do SansSCript (cena-3d-mundo.sscr)
// as deixa cair e a página já abre com tudo assentado.
style scene { scene.background: #0f1724; }
style #vista { y: 2.2; z: 7; rotateX: -16deg; camera.fov: 45deg; }
style #ceu { light.color: #8899bb; light.intensity: 0.35; }
style #sol { rotateX: -50deg; rotateY: 30deg; light.color: #fff2dd; light.intensity: 0.85; }
style #tampo { y: -1; scaleX: 8; scaleZ: 6; material.color: #3a4a5c; }
style #base { x: -0.8; y: 2; scaleX: 1.6; scaleY: 1; scaleZ: 1.6; material.color: #c9b28a; }
style #caixa { x: -0.6; y: 4; rotateY: 20deg; scaleX: 0.8; scaleY: 0.8; scaleZ: 0.8; material.color: #d6332b; material.roughness: 0.3; }
style #bola { x: 1.4; y: 3; z: 0.4; material.color: #e0c040; material.roughness: 0.2; }
style #bola2 { x: 1.5; y: 5; z: 0.3; scaleX: 0.6; scaleY: 0.6; scaleZ: 0.6; material.color: #3f8fe0; }
style #tijolo { x: 2.8; y: 1; z: -1; scaleX: 1.2; scaleY: 0.4; scaleZ: 0.6; material.color: #3fae6a; }
