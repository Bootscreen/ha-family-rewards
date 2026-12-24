# Family Rewards 0.3.0

Aufgaben, Punkte und Belohnungen für registrierte Home-Assistant-Personen.

## Installation über den Home-Assistant-Marktplatz

Unter Einstellungen → Marktplatz die Option zum Hinzufügen per Link wählen und `https://github.com/Bootscreen/ha-family-rewards` einfügen. Als Integration installieren.

## Manuelle Erstinstallation
Den Ordner custom_components/family_rewards nach /config/custom_components/family_rewards kopieren. Home Assistant neu starten. Unter Einstellungen → Geräte & Dienste → Integration hinzufügen → Family Rewards mindestens eine Person auswählen. Über Konfigurieren kann die Reihenfolge oder Auswahl später geändert werden.

Unter Punktekonto verwalten Administratoren Farben, Aufgaben, Belohnungen, Anfragen, Korrekturen und Benachrichtigungen. „Alle“ schließt später hinzugefügte Personen ein. Abgewählte Personen behalten ihre Historie, offene Reservierungen und Farbe. Ihr Sensor ist nicht verfügbar. Löschen und Neuanlegen einer HA-Person erzeugt eine neue Identität. Keine automatische Übernahme namensbasierter Konten aus 0.1.0.

Angemeldete Nutzer können über die WebSocket-API Aufgaben für aktive Teilnehmer abhaken und Belohnungen anfragen. Das System arbeitet auf Vertrauensbasis. Das Wandpanel wird separat eingerichtet. Der Sensor zeigt den Gesamtstand, available_points die frei verfügbaren Punkte.

## Alle X Tage

Unter Aufgaben „Alle X Tage“ auswählen und die Anzahl der Kalendertage eingeben. Bei zwei Tagen ist eine am Montag abgehakte Aufgabe ab Mittwoch um 00:00 Uhr Ortszeit wieder verfügbar. Der Abstand beginnt mit jeder Erledigung neu, pro Person oder bei gemeinsamen Aufgaben für alle zusammen. Korrigierte Buchungen zählen nicht. Änderungen am Intervall gelten auch für bisherige Erledigungen.

## Tests
Im Projektverzeichnis python tests/check.py ausführen.
