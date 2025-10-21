async function cadastrar(event) {
    event.preventDefault();
    
    const nome = document.getElementById('cadastroNome').value;
    const email = document.getElementById('cadastroEmail').value;
    const senha = document.getElementById('cadastroSenha').value;

    try {
        const res = await fetch('/cadastro', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                nome, 
                email, 
                senha, 
                role: 'paciente'  // Sempre paciente para cadastro público
            })
        });

        const data = await res.json();
        
        const mensagem = document.getElementById('mensagemCadastro');
        mensagem.innerText = data.mensagem;
        mensagem.style.color = data.success ? "green" : "red";

        if (data.success) {
            alert("Cadastro realizado com sucesso! Redirecionando...");
            setTimeout(() => {
                window.location.reload();
            }, 1000);
        }
    } catch (error) {
        console.error('Erro:', error);
        document.getElementById('mensagemCadastro').innerText = "Erro de conexão!";
        document.getElementById('mensagemCadastro').style.color = "red";
    }
    // Adicione event listeners para os botões
document.addEventListener('DOMContentLoaded', function() {
    // Botões de confirmar
    document.querySelectorAll('.btn-confirmar').forEach(button => {
        button.addEventListener('click', function() {
            const agendamentoId = this.getAttribute('data-id');
            if (agendamentoId) {
                confirmarConsulta(parseInt(agendamentoId));
            } else {
                alert('Erro: ID do agendamento não encontrado');
            }
        });
    });

    // Botões de cancelar
    document.querySelectorAll('.btn-cancelar').forEach(button => {
        button.addEventListener('click', function() {
            const agendamentoId = this.getAttribute('data-id');
            if (agendamentoId) {
                cancelarConsulta(parseInt(agendamentoId));
            } else {
                alert('Erro: ID do agendamento não encontrado');
            }
        });
    });
});

// Atualize as funções para receber o ID como parâmetro
async function confirmarConsulta(id) {
    if (!confirm('Deseja confirmar esta consulta?')) return;
    
    try {
        console.log('📨 Confirmando consulta ID:', id);
        
        const response = await fetch('/medico/confirmar_consulta', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ id: id })
        });
        
        const data = await response.json();
        console.log('📨 Resposta:', data);
        
        if (data.success) {
            alert('✅ Consulta confirmada com sucesso!');
            location.reload(); // Recarrega a página para atualizar os status
        } else {
            alert('❌ Erro: ' + data.mensagem);
        }
    } catch (error) {
        console.error('💥 Erro:', error);
        alert('❌ Erro ao confirmar consulta. Tente novamente.');
    }
}

async function cancelarConsulta(id) {
    if (!confirm('Deseja cancelar esta consulta?')) return;
    
    try {
        console.log('📨 Cancelando consulta ID:', id);
        
        const response = await fetch('/medico/cancelar_consulta', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ id: id })
        });
        
        const data = await response.json();
        console.log('📨 Resposta:', data);
        
        if (data.success) {
            alert('✅ Consulta cancelada com sucesso!');
            location.reload(); // Recarrega a página para atualizar os status
        } else {
            alert('❌ Erro: ' + data.mensagem);
        }
    } catch (error) {
        console.error('💥 Erro:', error);
        alert('❌ Erro ao cancelar consulta. Tente novamente.');
    }
}

// Adicione logs para debug
//document.addEventListener('DOMContentLoaded', function() {
    //console.log('🔍 Painel médico carregado');
  //  console.log('Agendamentos:', {{ agendamentos | tojson }});
//});//

}