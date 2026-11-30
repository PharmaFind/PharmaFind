-- Demonstração controlada, mesma sessão MySQL. Definir @oferta e @novo_preco antes de SOURCE.
-- Executar em base descartável. Um ponto/dia; última alteração do dia substitui somente esse ponto.
-- UPDATE de disponibilidade sem mudança de preço não gera observação.
SET SESSION time_zone='+00:00';
SET SESSION sql_mode=CONCAT_WS(',',@@SESSION.sql_mode,'STRICT_ALL_TABLES');
DROP TEMPORARY TABLE IF EXISTS u09_preco_validacao;
CREATE TEMPORARY TABLE u09_preco_validacao (ok BOOLEAN NOT NULL CHECK(ok=1));
START TRANSACTION;
INSERT INTO u09_preco_validacao SELECT COALESCE(@novo_preco>0 AND @novo_preco<=99999999.99
 AND @novo_preco=ROUND(@novo_preco,2) AND EXISTS
 (SELECT 1 FROM MEDICAMENTO_FARMACIA WHERE ID_MEDICAMENTO_FARMACIA=@oferta),0);
SELECT PRECO INTO @preco_anterior FROM MEDICAMENTO_FARMACIA
 WHERE ID_MEDICAMENTO_FARMACIA=@oferta FOR UPDATE;
INSERT INTO HISTORICO_PRECO (ID_MEDICAMENTO_FARMACIA,PRECO,DATA_REGISTRO)
 SELECT ID_MEDICAMENTO_FARMACIA,@novo_preco,DATE(UTC_TIMESTAMP()-INTERVAL 3 HOUR)
 FROM MEDICAMENTO_FARMACIA WHERE ID_MEDICAMENTO_FARMACIA=@oferta
 AND PRECO<>@novo_preco
 ON DUPLICATE KEY UPDATE PRECO=@novo_preco;
UPDATE MEDICAMENTO_FARMACIA SET PRECO=@novo_preco WHERE ID_MEDICAMENTO_FARMACIA=@oferta;
COMMIT;
DROP TEMPORARY TABLE u09_preco_validacao;
