fluxstyle 0.6;

style scene { scene.background: #bfe3f5; }
style #olhar { y: 1.4; z: 4.5; rotateX: -12deg; camera.fov: 45deg; }
style #ceu { light.color: #ddeeff; light.intensity: 0.45; }
style #sol { rotateX: -50deg; rotateY: 30deg; light.color: #fff4e0; }
style #grama { y: -0.6; scaleX: 16; scaleZ: 16; material.color: #6fae5b; }
// O mesmo arquivo duas vezes: o FS move, gira e tinge cada cópia.
style #casa { x: -0.7; }
style #vizinha { x: 1.3; z: -1; rotateY: 60deg; scaleX: 0.7; scaleY: 0.7; scaleZ: 0.7; material.color: #b0c8ff; }
