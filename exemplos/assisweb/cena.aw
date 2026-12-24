// AssisWeb + cena 3D: um clique (ou Enter pelo teclado) num model chama o onClick dele.
// O script só troca classes e texto; a cor vem do FluxStyle (.escolhida).
document.requireById("caixa").onClick(trocar);
document.requireById("bola").onClick(trocar);
console.log("cena pronta");

function trocar(event) {
    const alvo = event.target();
    const ligada = alvo.toggleClass("escolhida");
    document.requireById("placar").setTextFrom(makeText().add("Peças escolhidas: ").addNumber(document.queryAll(".escolhida").length()));
    if (ligada) { console.log("escolhida"); } else { console.log("solta"); }
}
