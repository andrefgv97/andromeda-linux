# vim: set ft=make :
# Andromeda Linux — comandos de ujust.
# Universal Blue importa este archivo desde /usr/share/ublue-os/justfile.

# Show Andromeda image, channel and version (imagen, canal y versión)
[group('andromeda')]
andromeda-info:
    @/usr/bin/andromeda info

# Switch channel: testing or stable (cambiar de canal)
[group('andromeda')]
andromeda-channel CHANNEL="":
    @/usr/bin/andromeda channel {{ CHANNEL }}

# Go back to plain Bazzite (volver a Bazzite)
[group('andromeda')]
andromeda-back-to-bazzite:
    @/usr/bin/andromeda bazzite
