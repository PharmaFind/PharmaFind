package com.pharmafind.repository;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

@Repository
public class HistoricoRepository {
    private final JdbcTemplate jdbc;
    public HistoricoRepository(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    public record Registro(int farmaciaId, LocalDate data, BigDecimal preco) {}
    public List<Registro> buscar(int medicamentoId, LocalDate inicio, LocalDate fim) {
        return jdbc.query("""
                SELECT o.ID_FARMACIA, h.DATA_REGISTRO, h.PRECO
                FROM HISTORICO_PRECO h JOIN MEDICAMENTO_FARMACIA o
                  ON o.ID_MEDICAMENTO_FARMACIA = h.ID_MEDICAMENTO_FARMACIA
                WHERE o.ID_MEDICAMENTO = ? AND h.DATA_REGISTRO BETWEEN ? AND ? AND h.PRECO > 0
                ORDER BY h.DATA_REGISTRO, o.ID_FARMACIA
                """, (rs, n) -> new Registro(rs.getInt(1), rs.getDate(2).toLocalDate(), rs.getBigDecimal(3)),
                medicamentoId, inicio, fim);
    }
    public boolean existeOferta(int medicamentoId, int farmaciaId) {
        return jdbc.queryForObject("SELECT COUNT(*) FROM MEDICAMENTO_FARMACIA WHERE ID_MEDICAMENTO=? AND ID_FARMACIA=?",
                Integer.class, medicamentoId, farmaciaId) > 0;
    }
}
