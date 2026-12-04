package com.erpstock.stock.configuration;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import java.util.Map;

@RestControllerAdvice
public class ParametreExceptionHandler {

    @ExceptionHandler(ParametreIntrouvableException.class)
    public ResponseEntity<Map<String, String>> introuvable(ParametreIntrouvableException e) {
        return ResponseEntity.status(HttpStatus.NOT_FOUND).body(Map.of("erreur", e.getMessage()));
    }

    @ExceptionHandler(ValeurInvalideException.class)
    public ResponseEntity<Map<String, String>> invalide(ValeurInvalideException e) {
        return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(Map.of("erreur", e.getMessage()));
    }
}