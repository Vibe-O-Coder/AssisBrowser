fluxstyle 0.3;
// Sem prioridade entre seletores: cada nó recebe background de uma regra só.
style .lampada { width: 200px; height: 40px; }
style .lampada:not(.acesa) { background: #303030; }
style .acesa { background: #ffd400; }
flow Forno {
    input quente: bool = state("forno.quente", false, scope: node);
    200px -> layout.width;
    40px -> layout.height;
    choose(quente, #d02000, #2040a0) -> paint.background;
}
bind .forno to Forno;
