function buscarUsuario() {

    let pesquisa = document
        .getElementById("pesquisaUsuario")
        .value
        .toLowerCase();

    let tabela = document.getElementById("tabelaUsuarios");

    let linhas = tabela.getElementsByTagName("tr");


    for (let i = 1; i < linhas.length; i++) {

        let texto = linhas[i].innerText.toLowerCase();

        if (texto.includes(pesquisa)) {

            linhas[i].style.display = "";

        } else {

            linhas[i].style.display = "none";

        }
    }
}