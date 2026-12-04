package com.erpstock.stock.configuration;

import jakarta.validation.constraints.NotBlank;

public record ModificationParametre(@NotBlank String valeur) {
}