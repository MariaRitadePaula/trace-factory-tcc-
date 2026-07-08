from flask import Flask, render_template, request, redirect, session
from conexao import conexao, cursor

app = Flask(__name__)
app.secret_key = "tsea"


@app.route("/")
def login():
    return render_template("login.html")
@app.route("/login", methods=["POST"])
def autenticar():

    matricula = request.form["matricula"]
    cpf = request.form["cpf"]

    cursor.execute(
        """
        SELECT * FROM usuarios
        WHERE matricula = %s AND cpf = %s
        """,
        (
            matricula,
            cpf
        )
    )

    usuario = cursor.fetchone()

    if usuario:
        session["usuario"] = usuario["nome"]
        return redirect("/dashboard")

    return "Matrícula ou CPF inválidos."


@app.route("/dashboard")
def dashboard():

    if "usuario" not in session:
        return redirect("/")
    cursor.execute("SELECT * FROM itens")
    itens = cursor.fetchall()

    cursor.execute("SELECT * FROM usuarios")
    usuarios = cursor.fetchall()

    cursor.execute("SELECT * FROM movimentacoes")
    movimentacoes = cursor.fetchall()

    cursor.execute(
        """
        SELECT * FROM itens
        WHERE estoque_atual <= estoque_minimo
        """
    )
    itens_criticos = cursor.fetchall()

    return render_template(
        "dashboard.html",
        itens=itens,
        usuarios=usuarios,
        movimentacoes=movimentacoes,
        itens_criticos=itens_criticos
    )


@app.route("/estoque")
def estoque():
    cursor.execute("SELECT * FROM itens")
    itens = cursor.fetchall()
    return render_template("estoque.html", itens=itens)


@app.route("/movimentacoes")
def movimentacoes():
    cursor.execute("SELECT * FROM usuarios")
    usuarios = cursor.fetchall()

    cursor.execute("SELECT * FROM itens")
    itens = cursor.fetchall()

    cursor.execute(
        """
        SELECT 
            movimentacoes.id_movimentacao,
            usuarios.nome AS nome_usuario,
            itens.nome AS nome_item,
            itens.localizacao,
            movimentacoes.tipo_movimentacao,
            movimentacoes.quantidade,
            movimentacoes.finalidade,
            movimentacoes.data_hora
        FROM movimentacoes
        INNER JOIN usuarios ON movimentacoes.id_usuario = usuarios.id_usuario
        INNER JOIN itens ON movimentacoes.id_item = itens.id_item
        ORDER BY movimentacoes.id_movimentacao DESC
        """
    )
    movimentacoes = cursor.fetchall()

    return render_template(
        "movimentacoes.html",
        usuarios=usuarios,
        itens=itens,
        movimentacoes=movimentacoes
    )


@app.route("/relatorios")
def relatorios():
    cursor.execute("SELECT * FROM itens")
    itens = cursor.fetchall()

    cursor.execute("SELECT * FROM usuarios")
    usuarios = cursor.fetchall()

    cursor.execute("SELECT * FROM movimentacoes")
    movimentacoes = cursor.fetchall()

    cursor.execute(
        """
        SELECT * FROM itens
        WHERE estoque_atual <= estoque_minimo
        """
    )
    itens_criticos = cursor.fetchall()

    cursor.execute(
        """
        SELECT 
            divergencias.id_divergencia,
            usuarios.nome AS nome_usuario,
            itens.nome AS nome_item,
            divergencias.quantidade_esperada,
            divergencias.quantidade_retirada,
            divergencias.diferenca,
            divergencias.data_hora
        FROM divergencias
        INNER JOIN usuarios ON divergencias.id_usuario = usuarios.id_usuario
        INNER JOIN itens ON divergencias.id_item = itens.id_item
        ORDER BY divergencias.id_divergencia DESC
        """
    )
    divergencias = cursor.fetchall()

    return render_template(
        "relatorios.html",
        itens=itens,
        usuarios=usuarios,
        movimentacoes=movimentacoes,
        itens_criticos=itens_criticos,
        divergencias=divergencias
    )


@app.route("/usuarios")
def usuarios():
    cursor.execute("SELECT * FROM usuarios")
    usuarios = cursor.fetchall()

    cursor.execute("SELECT * FROM perfis")
    perfis = cursor.fetchall()

    cursor.execute("SELECT * FROM setores")
    setores = cursor.fetchall()

    return render_template(
        "usuarios.html",
        usuarios=usuarios,
        perfis=perfis,
        setores=setores
    )


@app.route("/cadastrar_usuario", methods=["POST"])
def cadastrar_usuario():
    nome = request.form["nome"]
    matricula = request.form["matricula"]
    cpf = request.form["cpf"]
    id_perfil = request.form["id_perfil"]
    id_setor = request.form["id_setor"]

    cursor.execute(
        """
        INSERT INTO usuarios
        (nome, matricula, cpf, id_perfil, id_setor)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (nome, matricula, cpf, id_perfil, id_setor)
    )

    conexao.commit()

    return redirect("/usuarios")


@app.route("/cadastrar", methods=["POST"])
def cadastrar():
    nome = request.form["nome"]
    categoria = request.form["categoria"]
    peso_unitario = float(request.form["peso_unitario"])
    peso_atual = float(request.form["peso_atual"])
    estoque_minimo = int(request.form["estoque_minimo"])
    localizacao = request.form["localizacao"]

    if peso_unitario <= 0:
        return "Erro: o peso unitário deve ser maior que zero."

    estoque_atual = int(peso_atual / peso_unitario)

    cursor.execute(
        """
        INSERT INTO itens
        (
            nome,
            categoria,
            peso_unitario,
            peso_atual,
            estoque_atual,
            estoque_minimo,
            localizacao
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (
            nome,
            categoria,
            peso_unitario,
            peso_atual,
            estoque_atual,
            estoque_minimo,
            localizacao
        )
    )

    conexao.commit()

    return redirect("/dashboard")


@app.route("/registrar_movimentacao", methods=["POST"])
def registrar_movimentacao():
    id_usuario = request.form["id_usuario"]
    id_item = request.form["id_item"]
    tipo_movimentacao = request.form["tipo_movimentacao"]
    quantidade = int(request.form["quantidade"])
    finalidade = request.form["finalidade"]

    cursor.execute(
        """
        INSERT INTO movimentacoes
        (
            id_usuario,
            id_item,
            tipo_movimentacao,
            quantidade,
            finalidade
        )
        VALUES (%s, %s, %s, %s, %s)
        """,
        (
            id_usuario,
            id_item,
            tipo_movimentacao,
            quantidade,
            finalidade
        )
    )

    if tipo_movimentacao == "entrada":
        cursor.execute(
            """
            UPDATE itens
            SET estoque_atual = estoque_atual + %s
            WHERE id_item = %s
            """,
            (quantidade, id_item)
        )
    else:
        cursor.execute(
            """
            UPDATE itens
            SET estoque_atual = estoque_atual - %s
            WHERE id_item = %s
            """,
            (quantidade, id_item)
        )

    conexao.commit()

    return redirect("/movimentacoes")




@app.route("/picktolight")
def picktolight():

    cursor.execute("SELECT * FROM itens")
    itens = cursor.fetchall()

    return render_template(
        "picktolight.html",
        itens=itens
    )
@app.route("/excluir_item/<int:id_item>")
def excluir_item(id_item):

    if "usuario" not in session:
        return redirect("/")

    cursor.execute(
        "DELETE FROM itens WHERE id_item = %s",
        (id_item,)
    )

    conexao.commit()

    return redirect("/estoque")

@app.route("/monitoramento")
def monitoramento():

    cursor.execute(
        """
        SELECT 
            leituras_peso.id_leitura,
            itens.nome AS nome_item,
            leituras_peso.peso_inicial,
            leituras_peso.peso_atual,
            leituras_peso.diferenca,
            leituras_peso.data_hora
        FROM leituras_peso
        LEFT JOIN itens ON leituras_peso.id_item = itens.id_item
        ORDER BY leituras_peso.id_leitura DESC
        """
    )

    leituras = cursor.fetchall()

    print(leituras)

    return render_template(
        "monitoramento.html",
        leituras=leituras
    )

@app.route("/api/peso", methods=["POST"])
def receber_peso():

    dados = request.get_json()

    if not dados:
        return {"erro": "Nenhum dado recebido"}, 400

    id_item = dados.get("id_item")
    peso_inicial = dados.get("peso_inicial")
    peso_atual = dados.get("peso_atual")
    diferenca = dados.get("diferenca")

    cursor.execute(
        """
        INSERT INTO leituras_peso
        (id_item, peso_inicial, peso_atual, diferenca)
        VALUES (%s, %s, %s, %s)
        """,
        (
            id_item,
            peso_inicial,
            peso_atual,
            diferenca
        )
    )

    conexao.commit()

    return {"status": "ok", "mensagem": "Leitura salva com sucesso"}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)