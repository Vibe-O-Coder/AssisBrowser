// AssisWeb: node.append("x-tarefa") copia o componente do head para a lista;
// node.remove() tira. O navegador valida cada mudança como HTDL.
state.setInt("feitas", 0);
addTask();

function add(event) { addTask(); }

function addTask() {
    state.setInt("feitas", state.getInt("feitas") + 1);
    const item = document.requireById("lista").append("x-tarefa");
    item.addClass("tarefa");
    item.setTextFrom(makeText().add("Tarefa ").addNumber(state.getInt("feitas")));
    console.logNumber(document.queryAll(".tarefa").length());
}

function clear(event) {
    const items = document.queryAll(".tarefa");
    for (let i = 0; i < items.length(); i++) { items.at(i).remove(); }
    console.log("lista limpa");
}
