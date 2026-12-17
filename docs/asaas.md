# Proposta de integração com o Asaas (split de pagamento)

Proposta de arquitetura; **não implementada**. Baseada em
https://docs.asaas.com/docs/split-de-pagamentos (conferir a referência da API antes de implementar).

## Objetivo

A Lacrei cria a cobrança da consulta e uma parte do valor líquido vai direto para a conta Asaas
da pessoa profissional.

## Regras do Asaas consideradas

- Cada recebedor precisa de conta Asaas e `walletId`; o `walletId` de quem cria a cobrança não
  é informado no split.
- O split usa `fixedValue` e/ou `percentualValue` (sobre o `netValue`).
- O recurso precisa ser habilitado na conta principal, em Integrações > Segurança.
- Estornar a cobrança estorna os repasses.

## Modelagem

- `Profissional.asaas_wallet_id`
- `Pagamento`: consulta (FK), `asaas_payment_id` (único), valor, status.

## Fluxo

1. A consulta é agendada.
2. A API cria a cobrança no Asaas, com o split para o `walletId` do profissional.
3. A API grava o `Pagamento` como pendente e devolve o link de pagamento.
4. O Asaas avisa por webhook; a API atualiza o status.
5. Quando o split é liquidado, chega `PAYMENT_SPLIT_DONE`. Em `PAYMENT_SPLIT_DIVERGENCE_BLOCK`,
   a equipe é alertada para corrigir o valor no prazo.

## Cuidados

- Chave de API só em variável de ambiente; usar o sandbox em desenvolvimento e staging.
- Validar o token do webhook e processar cada evento uma única vez.
- Chamadas com timeout, fora da transação do banco, com nova tentativa controlada.
- Não enviar dados clínicos ao gateway (LGPD).
