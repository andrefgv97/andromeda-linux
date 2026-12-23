# El saludo de la terminal en una base que no trae el de Universal Blue (la de ARM).
# El paso 42 lo pone en /etc/profile.d/andromeda-saludo.sh. Para no verlo, crea el
# archivo ~/.config/no-show-user-motd.
case $- in
    *i*)
        if [ -z "${ANDROMEDA_SALUDADO:-}" ] && [ ! -e "${HOME}/.config/no-show-user-motd" ] \
            && [ -x /usr/libexec/andromeda-saludo ]; then
            ANDROMEDA_SALUDADO=1
            /usr/libexec/andromeda-saludo
        fi
        ;;
esac
