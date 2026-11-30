-- U09/#19. Migração aditiva e reexecutável. Selecionar o banco explicitamente.
-- Requer esquema consolidado 003b. DDL faz commit implícito; manter backup recuperável.
SET @u09_tem_imagem = (SELECT COUNT(*) FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='MEDICAMENTO' AND COLUMN_NAME='IMAGEM_URL');
SET @u09_ddl = IF(@u09_tem_imagem=0,
    'ALTER TABLE MEDICAMENTO ADD COLUMN IMAGEM_URL VARCHAR(255) NULL', 'DO 0');
PREPARE u09_migracao FROM @u09_ddl;
EXECUTE u09_migracao;
DEALLOCATE PREPARE u09_migracao;
