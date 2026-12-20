package com.example.demo;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class HelloController {

	record Message(String message) {}

	@GetMapping("/api/hello")
	Message hello(@RequestParam(defaultValue = "le monde") String name) {
		return new Message("Bonjour, " + name + " !");
	}

}
