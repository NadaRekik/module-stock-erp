package com.erpstock.stock.configuration;

import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/parametres")
public class ParametreController {

    private final ParametreService service;

    public ParametreController(ParametreService service) {
        this.service = service;
    }

    @GetMapping
    public List<Parametre> lister() {
        return service.lister();
    }

    @GetMapping("/{code}")
    public ResponseEntity<Parametre> lire(@PathVariable String code) {
        return service.chercher(code)
                .map(ResponseEntity::ok)
                .orElse(ResponseEntity.notFound().build());
    }
    @PutMapping("/{code}")
    public Parametre modifier(@PathVariable String code,
                              @Valid @RequestBody ModificationParametre requete) {
        return service.modifier(code, requete.valeur());
    }
}