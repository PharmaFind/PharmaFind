package com.pharmafind.service;

import com.pharmafind.model.Medicamento;
import com.pharmafind.repository.MedicamentoRepository;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Optional;

@Service
public class MedicamentoService {

    private final MedicamentoRepository repository;

    public MedicamentoService(MedicamentoRepository repository) {
        this.repository = repository;
    }

    public ResultadoBusca buscar(String termo) {
        if (termo == null || termo.isBlank()) {
            throw new ParametroInvalidoException("O termo de busca deve ser preenchido.");
        }
        String termoNormalizado = termo.trim();
        if (termoNormalizado.length() > 100) {
            throw new ParametroInvalidoException("O termo de busca deve ter no máximo 100 caracteres.");
        }
        return new ResultadoBusca(termoNormalizado, repository.buscarPorNome(termoNormalizado));
    }

    public Optional<Medicamento> buscarPorId(String id) {
        int idNumerico;
        try {
            idNumerico = Integer.parseInt(id);
        } catch (NumberFormatException exception) {
            throw new ParametroInvalidoException("O ID deve ser um inteiro positivo.");
        }
        if (idNumerico <= 0) {
            throw new ParametroInvalidoException("O ID deve ser um inteiro positivo.");
        }
        return repository.buscarPorId(idNumerico);
    }

    public static class MedicamentoNaoEncontradoException extends RuntimeException {
        public MedicamentoNaoEncontradoException() {
            super("Medicamento não encontrado.");
        }
    }

    public record ResultadoBusca(String termo, List<Medicamento> medicamentos) {
    }

    public static class ParametroInvalidoException extends RuntimeException {
        public ParametroInvalidoException(String mensagem) {
            super(mensagem);
        }
    }
}
