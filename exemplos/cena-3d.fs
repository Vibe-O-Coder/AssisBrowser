fluxstyle 0.5;

// Unidades de cena: as formas prontas têm tamanho 1. y para cima, z na direção de quem olha.
style scene { background: #dfe7ee; }
style #frente { y: 1.2; z: 5; rotateX: -12deg; }
style #sol { rotateX: -50deg; rotateY: -30deg; }
style #chao { y: -0.8; scaleX: 8; scaleZ: 8; background: #c9d3dc; }
// O pedestal tem a caixa dentro: ela herda a posição e a escala dele.
style #pedestal { y: -0.1; scaleX: 1.4; scaleY: 1.4; scaleZ: 1.4; background: #f4f6f8; }
style #caixa { y: 0.8; rotateY: 35deg; scaleX: 0.6; scaleY: 0.6; scaleZ: 0.6; background: #e4572e; }
style #bola { x: 1.8; y: -0.3; background: #2e86ab; }
