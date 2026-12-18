// AssisWeb (.aw): código no topo roda quando a página abre; sem fn main.
// O navegador compila este arquivo sozinho (assisbrowser-scripts).
const visits = storage.getInt("visits") + 1;
storage.setInt("visits", visits);
state.setInt("count", 0);
document.requireById("visits").setTextFrom(makeText().add("Visita número ").addNumber(visits));
showCount();
console.log("visitas pronto");

function increment(event) {
    state.setInt("count", state.getInt("count") + 1);
    showCount();
}

function reset(event) {
    state.setInt("count", 0);
    showCount();
    console.log("zerado");
}

function showCount() {
    document.requireById("count").setNumber(state.getInt("count"));
}
