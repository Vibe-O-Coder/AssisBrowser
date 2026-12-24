// onRest roda cada vez que o mundo da scene para depois de se mexer.
document.requireById("mesa").onRest(parou);
state.setInt("paradas", 0);
console.log("mesa pronta");

function parou(event) {
    const paradas = state.getInt("paradas") + 1;
    state.setInt("paradas", paradas);
    document.requireById("placar").setTextFrom(makeText().add("A bola parou ").addNumber(paradas).add(" vez(es)."));
    console.log("parou");
}
