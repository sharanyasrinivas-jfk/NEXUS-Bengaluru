package com.blrroadsafety.auth;

import java.time.Duration;
import java.time.Instant;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.oauth2.jose.jws.MacAlgorithm;
import org.springframework.security.oauth2.jwt.JwsHeader;
import org.springframework.security.oauth2.jwt.JwtClaimsSet;
import org.springframework.security.oauth2.jwt.JwtEncoder;
import org.springframework.security.oauth2.jwt.JwtEncoderParameters;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

@Service
class AuthService {
    static final Duration LIFETIME = Duration.ofMinutes(15);

    private final JdbcClient db;
    private final PasswordEncoder passwords;
    private final JwtEncoder tokens;
    private final String dummyHash;

    AuthService(JdbcClient db, PasswordEncoder passwords, JwtEncoder tokens) {
        this.db = db;
        this.passwords = passwords;
        this.tokens = tokens;
        this.dummyHash = passwords.encode("no-such-user");
    }

    private record User(String passwordHash, String role) {}

    String login(String username, String password) {
        var found = db.sql("SELECT password_hash, role FROM users WHERE username = ?")
                .param(username)
                .query((rs, n) -> new User(rs.getString(1), rs.getString(2)))
                .optional();
        boolean matches = passwords.matches(password, found.map(User::passwordHash).orElse(dummyHash));
        if (found.isEmpty() || !matches) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid credentials");
        }
        User user = found.get();
        Instant now = Instant.now();
        var claims = JwtClaimsSet.builder()
                .subject(username)
                .claim("role", user.role())
                .issuedAt(now)
                .expiresAt(now.plus(LIFETIME))
                .build();
        var header = JwsHeader.with(MacAlgorithm.HS256).build();
        return tokens.encode(JwtEncoderParameters.from(header, claims)).getTokenValue();
    }
}
