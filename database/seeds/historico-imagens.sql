-- U09/#19. FICTÍCIO. Requer 003b e 004. Reexecução no mesmo mês é idempotente.
SET NAMES utf8mb4;
SET @u09_hoje = COALESCE(@u09_data_referencia, DATE(UTC_TIMESTAMP() - INTERVAL 3 HOUR));
SET @u09_mes = DATE_SUB(@u09_hoje, INTERVAL DAYOFMONTH(@u09_hoje)-1 DAY);
DROP TEMPORARY TABLE IF EXISTS u09_imagens, u09_ofertas, u09_historicos, u09_validacao;
CREATE TEMPORARY TABLE u09_imagens (id INT PRIMARY KEY, nome VARCHAR(150), dosagem VARCHAR(50), apresentacao VARCHAR(150), imagem VARCHAR(255)) COLLATE=utf8mb4_unicode_ci;
INSERT INTO u09_imagens VALUES
(1001,'Dipirona','500 mg','20 comprimidos','assets/medicamentos/dipirona-500.svg'),
(1002,'Dipirona','1 g','10 comprimidos','assets/medicamentos/dipirona-1g.svg'),
(1003,'Paracetamol','750 mg','20 comprimidos','assets/medicamentos/paracetamol-750.svg'),
(1004,'Ibuprofeno','400 mg','10 cápsulas','assets/medicamentos/ibuprofeno-400.svg'),
(1005,'Loratadina','10 mg','12 comprimidos','assets/medicamentos/loratadina-10.svg'),
(1006,'Omeprazol','20 mg','28 cápsulas','assets/medicamentos/omeprazol-20.svg');
CREATE TEMPORARY TABLE u09_ofertas (id INT PRIMARY KEY, medicamento INT, farmacia INT, preco DECIMAL(10,2));
INSERT INTO u09_ofertas VALUES
(3001,1001,2001,8.99),(3002,1001,2002,10.99),(3003,1001,2003,7.50),
(3004,1002,2001,14),(3005,1002,2004,16),(3006,1003,2001,6.50),
(3007,1003,2002,7.25),(3008,1003,2003,5.99),(3009,1005,2002,12),
(3010,1006,2001,15.90),(3011,1006,2002,15.90),(3012,1006,2004,18.50),
(3013,1004,2001,11.50);
CREATE TEMPORARY TABLE u09_historicos (oferta INT, data DATE, preco DECIMAL(10,2), PRIMARY KEY(oferta,data));
-- Ponto mensal no dia 20 dos meses encerrados e dia 1 do mês corrente.
INSERT INTO u09_historicos
SELECT o.id, DATE_ADD(DATE_SUB(@u09_mes, INTERVAL meses.n MONTH), INTERVAL IF(meses.n=0,0,19) DAY),
 o.preco + CASE MOD(o.id,4)
 WHEN 0 THEN meses.n * 0.80
 WHEN 1 THEN -meses.n * 0.50
 WHEN 2 THEN 0
 ELSE CASE WHEN meses.n IN (4,5) THEN 4.00 WHEN meses.n IN (2,3) THEN -1.00 ELSE 0 END END
FROM u09_ofertas o CROSS JOIN (SELECT 0 n UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5) meses;
-- Mínimo intramensal anterior ao fechamento, não substitui o último ponto mensal.
INSERT INTO u09_historicos SELECT id, DATE_SUB(@u09_mes, INTERVAL 2 MONTH), GREATEST(0.01,preco-2.00) FROM u09_ofertas;
CREATE TEMPORARY TABLE u09_validacao (ok BOOLEAN NOT NULL CHECK(ok=1));
START TRANSACTION;
SET @u09_ok = (SELECT COUNT(*) FROM MEDICAMENTO m JOIN u09_imagens i ON m.ID_MEDICAMENTO=i.id
 WHERE m.NOME=i.nome AND m.DOSAGEM=i.dosagem AND m.APRESENTACAO=i.apresentacao
 AND (m.IMAGEM_URL IS NULL OR m.IMAGEM_URL=i.imagem))=6;
SET @u09_ok = @u09_ok AND NOT EXISTS (SELECT 1 FROM u09_ofertas s JOIN MEDICAMENTO_FARMACIA o
 ON o.ID_MEDICAMENTO_FARMACIA=s.id OR (o.ID_MEDICAMENTO=s.medicamento AND o.ID_FARMACIA=s.farmacia)
 WHERE o.ID_MEDICAMENTO_FARMACIA<>s.id OR o.ID_MEDICAMENTO<>s.medicamento OR o.ID_FARMACIA<>s.farmacia OR o.PRECO<>s.preco);
SET @u09_ok = @u09_ok AND (SELECT COUNT(*) FROM MEDICAMENTO_FARMACIA WHERE ID_MEDICAMENTO_FARMACIA BETWEEN 3001 AND 3012)=12;
SET @u09_ok = @u09_ok AND NOT EXISTS (SELECT 1 FROM u09_historicos s JOIN HISTORICO_PRECO h
 ON h.ID_MEDICAMENTO_FARMACIA=s.oferta AND h.DATA_REGISTRO=s.data WHERE h.PRECO<>s.preco);
SET @u09_ok = @u09_ok AND NOT EXISTS (SELECT 1 FROM HISTORICO_PRECO h JOIN u09_ofertas s ON s.id=h.ID_MEDICAMENTO_FARMACIA
 WHERE h.DATA_REGISTRO>=@u09_mes AND h.DATA_REGISTRO<=@u09_hoje AND h.PRECO<>s.preco);
INSERT INTO u09_validacao VALUES (@u09_ok);
-- Oferta adicional de Ibuprofeno autorizada pelo solicitante em 30/11/2026.
INSERT INTO MEDICAMENTO_FARMACIA (ID_MEDICAMENTO_FARMACIA,ID_MEDICAMENTO,ID_FARMACIA,PRECO,DISPONIVEL,DATA_ATUALIZACAO)
SELECT 3013,1004,2001,11.50,1,'2026-11-30 12:00:00' WHERE @u09_ok AND NOT EXISTS
 (SELECT 1 FROM MEDICAMENTO_FARMACIA WHERE ID_MEDICAMENTO_FARMACIA=3013);
UPDATE MEDICAMENTO m JOIN u09_imagens i ON m.ID_MEDICAMENTO=i.id SET m.IMAGEM_URL=i.imagem WHERE @u09_ok AND m.IMAGEM_URL IS NULL;
INSERT INTO HISTORICO_PRECO (ID_MEDICAMENTO_FARMACIA,DATA_REGISTRO,PRECO)
SELECT s.oferta,s.data,s.preco FROM u09_historicos s WHERE @u09_ok AND NOT EXISTS
 (SELECT 1 FROM HISTORICO_PRECO h WHERE h.ID_MEDICAMENTO_FARMACIA=s.oferta AND h.DATA_REGISTRO=s.data);
COMMIT;
DROP TEMPORARY TABLE u09_imagens,u09_ofertas,u09_historicos,u09_validacao;
SELECT 'U09: 6 imagens, 13 ofertas, 91 pontos históricos; reexecução idêntica preserva registros.' AS resultado;
