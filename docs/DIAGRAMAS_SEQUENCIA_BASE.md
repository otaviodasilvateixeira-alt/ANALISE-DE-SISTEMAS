# Diagramas de sequência-base — TechControl

> **Status:** provisório para estudo e desenvolvimento.
>
> Estes diagramas foram elaborados a partir do `docs/AGENTS.md`, pois os diagramas oficiais do grupo ainda não estão disponíveis. Eles devem ser comparados e alinhados com o trabalho integrado antes da entrega acadêmica.

## Como visualizar

Os diagramas estão escritos em Mermaid. Eles podem ser visualizados no VS Code com uma extensão de Mermaid, no GitHub ou em um editor compatível.

## UC23 — Autenticar-se

Objetivo: permitir que Atendente, Técnico ou Administrador entre no sistema com login e senha válidos.

```mermaid
sequenceDiagram
    actor Usuario as Usuário
    participant Tela as Tela de login
    participant Auth as Serviço de autenticação
    participant UsuarioDAO as DAO de usuários
    participant Banco as SQLite

    Usuario->>Tela: Informa login e senha
    Tela->>Auth: Solicita autenticação(login, senha)
    Auth->>UsuarioDAO: Busca usuário ativo pelo login
    UsuarioDAO->>Banco: SELECT usuário por login
    Banco-->>UsuarioDAO: Dados do usuário ou nenhum resultado
    UsuarioDAO-->>Auth: Usuário encontrado
    Auth->>Auth: Verifica hash da senha e situação ativa

    alt Credenciais válidas e usuário ativo
        Auth-->>Tela: Autenticação aprovada e perfil
        Tela-->>Usuario: Exibe painel permitido
    else Credenciais inválidas ou usuário inativo
        Auth-->>Tela: Rejeita autenticação
        Tela-->>Usuario: Exibe mensagem de erro
    end
```

Regras relacionadas: RF16, RNF02, RNF06 e RN14.

## UC07 — Abrir ordem de serviço

Objetivo: registrar uma OS associada a um cliente, a um equipamento e ao atendente responsável.

```mermaid
sequenceDiagram
    actor Atendente
    participant Tela as Tela de abertura de OS
    participant OSService as Serviço de OS
    participant ClienteDAO as DAO de clientes
    participant EquipDAO as DAO de equipamentos
    participant OSDAO as DAO de OS
    participant Banco as SQLite

    Atendente->>Tela: Informa cliente, equipamento e defeito
    Tela->>OSService: Solicita abertura da OS
    OSService->>ClienteDAO: Consulta cliente
    ClienteDAO->>Banco: SELECT cliente
    Banco-->>ClienteDAO: Cliente
    ClienteDAO-->>OSService: Cliente válido
    OSService->>EquipDAO: Consulta equipamento e seu cliente
    EquipDAO->>Banco: SELECT equipamento
    Banco-->>EquipDAO: Equipamento
    EquipDAO-->>OSService: Equipamento válido
    OSService->>OSService: Valida vínculo cliente/equipamento

    alt Dados válidos
        OSService->>OSDAO: Cria OS com estado Aberta e atendente
        OSDAO->>Banco: INSERT ordem de serviço
        Banco-->>OSDAO: Número da OS
        OSDAO-->>OSService: OS criada
        OSService-->>Tela: Confirma abertura
        Tela-->>Atendente: Exibe número da OS
    else Dados inválidos
        OSService-->>Tela: Retorna erro de validação
        Tela-->>Atendente: Exibe mensagem de correção
    end
```

Regras relacionadas: RF04, RF16, RNF01, RNF02 e RN16.

## UC11 — Registrar decisão do orçamento

Objetivo: registrar a aprovação ou recusa de um orçamento pendente.

```mermaid
sequenceDiagram
    actor Atendente
    participant Tela as Tela de decisão
    participant OrcService as Serviço de orçamento
    participant OrcDAO as DAO de orçamento
    participant OSDAO as DAO de OS
    participant Banco as SQLite

    Atendente->>Tela: Seleciona OS e informa aprovação ou recusa
    Tela->>OrcService: Envia decisão
    OrcService->>OrcDAO: Busca orçamento pendente da OS
    OrcDAO->>Banco: SELECT orçamento pendente
    Banco-->>OrcDAO: Orçamento ou ausência
    OrcDAO-->>OrcService: Orçamento pendente
    OrcService->>OrcService: Valida situação e responsável

    alt Aprovação
        OrcService->>Banco: Inicia transação
        OrcService->>OrcDAO: Registra aprovação, data e responsável
        OrcService->>OSDAO: Atualiza OS para Aguardando reparo
        OrcService->>Banco: Confirma transação
        OrcService-->>Tela: Aprovação registrada
    else Recusa
        OrcService->>Banco: Inicia transação
        OrcService->>OrcDAO: Registra recusa, data e responsável
        OrcService->>OSDAO: Atualiza OS para Recusada
        OrcService->>Banco: Confirma transação
        OrcService-->>Tela: Recusa registrada
    else Orçamento inválido ou não pendente
        OrcService-->>Tela: Retorna erro
    end

    Tela-->>Atendente: Exibe resultado da operação
```

Regras relacionadas: RF07, RF08, RN05, RN15 e RNF05.

## UC13 — Registrar consumo de peça

Objetivo: registrar a saída de uma peça usada no reparo, atualizando o estoque com segurança.

> Este fluxo é o mais sensível às divergências mencionadas no `AGENTS.md`. A ordem abaixo usa validação inicial, confirmação e revalidação dentro da transação. O encaminhamento para “Aguardando peça” ainda precisa ser confirmado com o grupo.

```mermaid
sequenceDiagram
    actor Tecnico as Técnico
    participant Tela as Tela de consumo
    participant EstoqueService as Serviço de estoque
    participant OSDAO as DAO de OS
    participant PecaDAO as DAO de peças
    participant MovDAO as DAO de movimentações
    participant Banco as SQLite

    Tecnico->>Tela: Informa OS, peça e quantidade
    Tela->>EstoqueService: Solicita validação inicial
    EstoqueService->>OSDAO: Consulta situação da OS
    OSDAO->>Banco: SELECT OS
    Banco-->>OSDAO: OS
    OSDAO-->>EstoqueService: OS em reparo
    EstoqueService->>PecaDAO: Consulta peça e saldo atual
    PecaDAO->>Banco: SELECT peça
    Banco-->>PecaDAO: Peça e saldo
    PecaDAO-->>EstoqueService: Dados da peça
    EstoqueService->>EstoqueService: Valida quantidade positiva e saldo suficiente

    alt Validação inicial aprovada
        EstoqueService-->>Tela: Mostra resumo para confirmação
        Tecnico->>Tela: Confirma consumo
        Tela->>EstoqueService: Envia confirmação e chave de operação
        EstoqueService->>Banco: BEGIN IMMEDIATE
        EstoqueService->>PecaDAO: Reconsulta saldo dentro da transação
        PecaDAO->>Banco: SELECT saldo atualizado
        Banco-->>PecaDAO: Saldo atualizado
        PecaDAO-->>EstoqueService: Saldo atualizado
        EstoqueService->>EstoqueService: Revalida saldo e idempotência

        alt Saldo ainda suficiente e operação inédita
            EstoqueService->>PecaDAO: Atualiza saldo
            EstoqueService->>MovDAO: Registra saída vinculada à OS
            MovDAO->>Banco: INSERT movimentação
            EstoqueService->>Banco: COMMIT
            EstoqueService-->>Tela: Consumo registrado
            Tela-->>Tecnico: Exibe confirmação
        else Saldo insuficiente ou operação duplicada
            EstoqueService->>Banco: ROLLBACK
            EstoqueService-->>Tela: Rejeita operação
            Tela-->>Tecnico: Exibe motivo
        end
    else Dados inválidos ou OS não está em reparo
        EstoqueService-->>Tela: Rejeita antes da confirmação
        Tela-->>Tecnico: Exibe mensagem de correção
    end
```

Regras relacionadas: RF09, RF10, RN02, RN03, RN10, RNF04 e RNF05.

## UC01 — Cadastrar cliente

```mermaid
sequenceDiagram
    actor Atendente
    participant Tela as Tela de cliente
    participant ClienteService as Serviço de clientes
    participant ClienteDAO as DAO de clientes
    participant Banco as SQLite

    Atendente->>Tela: Informa dados do cliente
    Tela->>ClienteService: Solicita cadastro
    ClienteService->>ClienteService: Valida campos obrigatórios

    alt Dados válidos
        ClienteService->>ClienteDAO: Insere cliente
        ClienteDAO->>Banco: INSERT cliente
        Banco-->>ClienteDAO: Cliente criado
        ClienteDAO-->>ClienteService: Cadastro concluído
        ClienteService-->>Tela: Confirma cadastro
        Tela-->>Atendente: Exibe cliente cadastrado
    else Dados inválidos
        ClienteService-->>Tela: Retorna erros de validação
        Tela-->>Atendente: Solicita correção
    end
```

Regras relacionadas: RF01, RNF01, RNF02 e RNF03.

## UC08 — Consultar ordens de serviço

```mermaid
sequenceDiagram
    actor Usuario as Atendente, Técnico ou Administrador
    participant Tela as Tela de consulta de OS
    participant OSService as Serviço de OS
    participant OSDAO as DAO de OS
    participant Banco as SQLite

    Usuario->>Tela: Informa filtros de consulta
    Tela->>OSService: Solicita lista de OS
    OSService->>OSService: Verifica permissão do perfil
    OSService->>OSDAO: Consulta por número, cliente ou situação
    OSDAO->>Banco: SELECT parametrizado
    Banco-->>OSDAO: Lista de OS
    OSDAO-->>OSService: Resultados

    alt Usuário autorizado
        OSService-->>Tela: Retorna resultados
        Tela-->>Usuario: Exibe lista e histórico permitido
    else Usuário não autorizado
        OSService-->>Tela: Retorna acesso negado
        Tela-->>Usuario: Exibe mensagem de permissão
    end
```

Regras relacionadas: RF05, RNF02, RNF03 e RNF04.

## UC12 — Registrar execução do reparo

```mermaid
sequenceDiagram
    actor Tecnico as Técnico
    participant Tela as Tela de reparo
    participant ReparoService as Serviço de reparo
    participant OSDAO as DAO de OS
    participant OrcDAO as DAO de orçamento
    participant ExecDAO as DAO de execução
    participant Banco as SQLite

    Tecnico->>Tela: Seleciona OS e solicita iniciar/retomar reparo
    Tela->>ReparoService: Envia solicitação
    ReparoService->>OSDAO: Consulta situação da OS
    ReparoService->>OrcDAO: Consulta decisão do orçamento
    OrcDAO->>Banco: SELECT orçamento aprovado
    Banco-->>OrcDAO: Orçamento aprovado
    ReparoService->>ReparoService: Verifica aprovação e peças necessárias

    alt Pode iniciar ou retomar
        ReparoService->>Banco: Inicia transação
        ReparoService->>ExecDAO: Registra atividade, data e responsável
        ExecDAO->>Banco: INSERT execução
        ReparoService->>OSDAO: Atualiza situação para Em reparo
        OSDAO->>Banco: UPDATE OS
        ReparoService->>Banco: Confirma transação
        ReparoService-->>Tela: Reparo iniciado/retomado
        Tela-->>Tecnico: Exibe situação atualizada
    else Sem aprovação ou condição inválida
        ReparoService-->>Tela: Rejeita operação
        Tela-->>Tecnico: Exibe motivo
    end
```

Regras relacionadas: RF09, RN01, RNF02 e RNF05.

## UC19 e UC20 — Pagamento e entrega

```mermaid
sequenceDiagram
    actor Atendente
    participant Tela as Tela financeira
    participant Financeiro as Serviço financeiro
    participant OSDAO as DAO de OS
    participant PagDAO as DAO de pagamentos
    participant Banco as SQLite

    Atendente->>Tela: Seleciona OS e informa pagamento
    Tela->>Financeiro: Solicita registro do pagamento
    Financeiro->>OSDAO: Consulta OS concluída e valor aprovado
    Financeiro->>PagDAO: Verifica pagamento existente
    PagDAO->>Banco: SELECT pagamento por OS
    Banco-->>PagDAO: Nenhum pagamento duplicado
    Financeiro->>Financeiro: Valida valor integral e forma de pagamento

    alt Pagamento válido
        Financeiro->>Banco: Inicia transação
        Financeiro->>PagDAO: Registra valor, forma, data e responsável
        PagDAO->>Banco: INSERT pagamento
        Financeiro->>Banco: Confirma transação
        Financeiro-->>Tela: Pagamento registrado
        Tela-->>Atendente: Permite emitir recibo
        Atendente->>Tela: Solicita entrega
        Tela->>Financeiro: Solicita registro da entrega
        Financeiro->>OSDAO: Atualiza OS para Entregue
        OSDAO->>Banco: UPDATE OS preservando resultado anterior
        Financeiro-->>Tela: Entrega registrada
        Tela-->>Atendente: Exibe confirmação
    else Pagamento inválido ou ausente
        Financeiro-->>Tela: Rejeita pagamento/entrega
        Tela-->>Atendente: Exibe motivo
    end
```

Regras relacionadas: RF12, RF13, RF14, RN07, RN11 e RNF05.

## Pontos que precisam ser confirmados

- Se a falta de peça deve ser encaminhada exclusivamente pelo UC12 ou por uma operação direta.
- Se a confirmação deve aparecer antes ou depois da validação inicial no diagrama oficial.
- Quais estados exatos da OS permitem o UC18.
- Como os nomes das operações serão escritos nos diagramas do trabalho.
- Se os atores e mensagens devem seguir uma convenção específica do professor.

## Próxima revisão

Após o grupo disponibilizar os diagramas oficiais, comparar cada fluxo com este arquivo e registrar as diferenças. Somente depois dessa comparação os diagramas poderão ser tratados como versão acadêmica final.
