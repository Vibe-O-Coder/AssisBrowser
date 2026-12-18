// AssisWeb: classes e estado por nó mudam o FluxStyle, e um temporizador
// conta o tempo. Abra lampadas.htdl (a folha vizinha é lampadas.fs).
state.setInt("ticks", 0);
timers.every(100, tick);
console.log("lampadas pronto");

function toggle(event) {
    if (document.requireById("sala").toggleClass("acesa")) {
        console.log("sala acesa");
    } else {
        console.log("sala apagada");
    }
}

function heat(event) {
    const card = document.requireById("forno");
    card.setState("forno.quente", 1 - card.getState("forno.quente"));
}

function tick(event) {
    state.setInt("ticks", state.getInt("ticks") + 1);
    document.requireById("tempo").setTextFrom(makeText().add("Ticks: ").addNumber(state.getInt("ticks")));
}
