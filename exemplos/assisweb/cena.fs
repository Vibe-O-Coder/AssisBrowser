fluxstyle 1.0;
// Sem prioridade entre seletores: cada model recebe material.color de uma regra só.
style scene { scene.background: #ffffff; }
style #caixa { x: -1; }
style #bola { x: 1; }
style .peca:not(.escolhida) { material.color: #808080; }
style .escolhida { material.color: #d6332b; }
