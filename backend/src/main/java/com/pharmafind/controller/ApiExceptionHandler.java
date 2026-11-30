package com.pharmafind.controller;

import com.pharmafind.dto.ApiErrorResponse;
import com.pharmafind.service.MedicamentoService;
import org.springframework.dao.DataAccessResourceFailureException;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

@RestControllerAdvice
public class ApiExceptionHandler {

    @ExceptionHandler(com.pharmafind.service.HistoricoService.NaoEncontradoException.class)
    public ResponseEntity<ApiErrorResponse> historicoNaoEncontrado(com.pharmafind.service.HistoricoService.NaoEncontradoException exception) {
        return ResponseEntity.status(HttpStatus.NOT_FOUND).body(ApiErrorResponse.of(exception.codigo(), exception.getMessage()));
    }

    @ExceptionHandler(MedicamentoService.ParametroInvalidoException.class)
    public ResponseEntity<ApiErrorResponse> parametroInvalido(MedicamentoService.ParametroInvalidoException exception) {
        return ResponseEntity.badRequest()
                .body(ApiErrorResponse.of("PARAMETRO_INVALIDO", exception.getMessage()));
    }

    @ExceptionHandler(HttpMessageNotReadableException.class)
    public ResponseEntity<ApiErrorResponse> requisicaoMalformada(HttpMessageNotReadableException exception) {
        return ResponseEntity.badRequest()
                .body(ApiErrorResponse.of("PARAMETRO_INVALIDO", "O corpo da requisição não contém JSON válido."));
    }

    @ExceptionHandler(MedicamentoService.MedicamentoNaoEncontradoException.class)
    public ResponseEntity<ApiErrorResponse> medicamentoNaoEncontrado(
            MedicamentoService.MedicamentoNaoEncontradoException exception) {
        return ResponseEntity.status(HttpStatus.NOT_FOUND)
                .body(ApiErrorResponse.of("MEDICAMENTO_NAO_ENCONTRADO", exception.getMessage()));
    }

    @ExceptionHandler({DataAccessResourceFailureException.class, org.springframework.transaction.CannotCreateTransactionException.class})
    public ResponseEntity<ApiErrorResponse> dadosIndisponiveis(RuntimeException exception) {
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE)
                .body(ApiErrorResponse.of("DADOS_INDISPONIVEIS", "Não foi possível consultar os dados agora."));
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<ApiErrorResponse> erroInterno(Exception exception) {
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                .body(ApiErrorResponse.of("ERRO_INTERNO", "Ocorreu um erro inesperado."));
    }
}
