/*
    andromeda-cara CARA [ARGUMENTO]: abre una cara del Cubo, a pantalla completa y con su propio
    programa en la barra de tareas.

    La cara es un archivo QML, /usr/share/andromeda/caras/CARA/main.qml, con una ventana adentro.
    Si ya está abierta, esta corrida solo le entrega el argumento y el permiso de ponerse al frente,
    y termina. En la ventana puede haber una función llamada(argumento), que recibe los dos casos.

    Usa solo lo público de Qt 6, para que un cambio de versión de la base no la rompa.

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

#include <QClipboard>
#include <QDBusConnection>
#include <QDBusConnectionInterface>
#include <QDBusMessage>
#include <QDBusVirtualObject>
#include <QDir>
#include <QFileInfo>
#include <QGuiApplication>
#include <QIcon>
#include <QMimeData>
#include <QQmlApplicationEngine>
#include <QQuickTextDocument>
#include <QQuickWindow>
#include <QRegularExpression>
#include <QTextBlockFormat>
#include <QTextCursor>
#include <QTextDocument>
#include <QTimer>

#include <cstdio>

using namespace Qt::StringLiterals;

namespace
{
constexpr auto OBJETO = "/cara"_L1;
constexpr auto INTERFAZ = "org.andromedalinux.Cara"_L1;

void llamar(QQuickWindow *ventana, const QString &argumento)
{
    if (ventana->metaObject()->indexOfMethod("llamada(QVariant)") >= 0) {
        QMetaObject::invokeMethod(ventana, "llamada", Q_ARG(QVariant, argumento));
    }
}

}

/* Lo poco que QML no puede hacer solo. Se usa así: import org.andromeda.cara; Cara.renglones(…) */
class Ayudante : public QObject
{
    Q_OBJECT

public:
    explicit Ayudante(QObject *padre = nullptr)
        : QObject(padre)
    {
        m_seOlvida.setSingleShot(true);
        m_seOlvida.setInterval(30000);
        connect(&m_seOlvida, &QTimer::timeout, this, &Ayudante::olvidar);
        connect(QGuiApplication::clipboard(), &QClipboard::selectionChanged, this, [this] {
            if (m_reservada && QGuiApplication::clipboard()->ownsSelection()) {
                QGuiApplication::clipboard()->clear(QClipboard::Selection);
            }
        });
    }

    /* Qt le ofrece a los demás programas todo lo que se escoge con el ratón, sin copiarlo (es lo que
       pega el botón de en medio). En una cara reservada, no. */
    Q_INVOKABLE void reservada(bool si)
    {
        m_reservada = si;
    }

    /* El espacio entre renglones de un TextEdit, en porcentaje. Los que se escriban después lo
       heredan; hay que repetirlo al cambiar todo el texto. Deshacer empieza de cero. */
    Q_INVOKABLE void renglones(QQuickTextDocument *documento, qreal porciento) const
    {
        if (!documento || !documento->textDocument()) {
            return;
        }
        QTextBlockFormat formato;
        formato.setLineHeight(porciento, QTextBlockFormat::ProportionalHeight);
        QTextCursor cursor(documento->textDocument());
        cursor.select(QTextCursor::Document);
        cursor.mergeBlockFormat(formato);
        documento->textDocument()->clearUndoRedoStacks();
    }

    /* Copia algo que no debe quedarse. Lleva la marca que usan los gestores de contraseñas, y con ella
       los historiales del portapapeles no lo guardan; al medio minuto se olvida solo. */
    Q_INVOKABLE void copiarEnSecreto(const QString &texto)
    {
        auto *datos = new QMimeData;
        datos->setText(texto);
        datos->setData(u"x-kde-passwordManagerHint"_s, "secret");
        QGuiApplication::clipboard()->setMimeData(datos);
        m_secreto = true;
        m_seOlvida.start();
    }

    /* Vacía el portapapeles, si lo que tiene sigue siendo eso. Lo que hayas copiado después no se toca. */
    Q_INVOKABLE void olvidar()
    {
        m_seOlvida.stop();
        if (m_secreto && QGuiApplication::clipboard()->ownsClipboard()) {
            QGuiApplication::clipboard()->clear();
        }
        m_secreto = false;
    }

private:
    QTimer m_seOlvida;
    bool m_secreto = false;
    bool m_reservada = false;
};

namespace
{
/* Que ninguna cara deje a nadie encerrado. Al cerrarla (con Alt + F4, al apagar o al cerrar sesión) primero
   guarda y devuelve lo prestado, y para eso se toma hasta seis segundos. Si después de ocho sigue ahí, algo
   se le atoró: se va de todos modos, y el servicio del Cubo devuelve lo que quede. */
class Salida : public QObject
{
public:
    explicit Salida(QQuickWindow *ventana)
        : QObject(ventana)
    {
        ventana->installEventFilter(this);
        m_yaEstuvo.setSingleShot(true);
        m_yaEstuvo.setInterval(8000);
        connect(&m_yaEstuvo, &QTimer::timeout, this, [] {
            std::fprintf(stderr, "%s no se cerró cuando se le pidió: se cierra a la fuerza.\n", qUtf8Printable(QGuiApplication::applicationName()));
            // No quit(): ese le vuelve a preguntar a la ventana, y otra vez diría que no.
            QCoreApplication::exit(1);
        });
    }

    bool eventFilter(QObject *, QEvent *evento) override
    {
        if (evento->type() == QEvent::Close && !m_yaEstuvo.isActive()) {
            m_yaEstuvo.start();
        }
        return false;
    }

private:
    QTimer m_yaEstuvo;
};

/* La puerta por la que entra quien la vuelve a abrir. */
class Puerta : public QDBusVirtualObject
{
public:
    explicit Puerta(QQuickWindow *ventana, QObject *padre)
        : QDBusVirtualObject(padre)
        , m_ventana(ventana)
    {
    }

    QString introspect(const QString &) const override
    {
        return u"<interface name=\"org.andromedalinux.Cara\"><method name=\"Abrir\"><arg type=\"s\" direction=\"in\"/><arg type=\"s\" direction=\"in\"/></method></interface>"_s;
    }

    bool handleMessage(const QDBusMessage &mensaje, const QDBusConnection &sesion) override
    {
        if (mensaje.interface() != INTERFAZ || mensaje.member() != "Abrir"_L1 || mensaje.signature() != "ss"_L1) {
            return false;
        }
        const QString permiso = mensaje.arguments().at(1).toString();
        if (!permiso.isEmpty()) {
            // Qt lo toma de aquí al pedir el frente, y lo borra.
            qputenv("XDG_ACTIVATION_TOKEN", permiso.toUtf8());
        }
        sesion.send(mensaje.createReply());
        llamar(m_ventana, mensaje.arguments().at(0).toString());
        // No «show()»: le quitaría la pantalla completa a una ventana que ya la tiene.
        m_ventana->setWindowStates(m_ventana->windowStates() & ~Qt::WindowMinimized);
        m_ventana->setVisible(true);
        m_ventana->raise();
        m_ventana->requestActivate();
        return true;
    }

private:
    QQuickWindow *m_ventana;
};
}

int main(int argc, char **argv)
{
    QGuiApplication app(argc, argv);
    const QStringList dichos = app.arguments().mid(1);
    static const QRegularExpression valida(u"^[a-z]+$"_s);
    const QString cara = dichos.value(0), argumento = dichos.value(1);
    const QString carpeta = qEnvironmentVariable("ANDROMEDA_CARAS", u"/usr/share/andromeda/caras"_s);
    const QString archivo = carpeta + u'/' + cara + "/main.qml"_L1;
    if (!valida.match(cara).hasMatch() || !QFileInfo::exists(archivo)) {
        std::fprintf(stderr, "Uso: andromeda-cara CARA [ARGUMENTO]. No encuentro la cara «%s».\n", qUtf8Printable(cara));
        return 2;
    }
    const QString nombre = "andromeda-"_L1 + cara;
    QGuiApplication::setApplicationName(nombre);
    QGuiApplication::setOrganizationDomain(u"andromedalinux.org"_s);
    QGuiApplication::setDesktopFileName(nombre);
    QGuiApplication::setWindowIcon(QIcon::fromTheme(nombre));

    QDBusConnection sesion = QDBusConnection::sessionBus();
    const QString direccion = "org.andromedalinux.Cara."_L1 + cara;
    if (sesion.isConnected() && !sesion.registerService(direccion)) {
        QDBusMessage pide = QDBusMessage::createMethodCall(direccion, OBJETO, INTERFAZ, u"Abrir"_s);
        pide << argumento << qEnvironmentVariable("XDG_ACTIVATION_TOKEN");
        const QDBusMessage contesta = sesion.call(pide, QDBus::Block, 5000);
        if (contesta.type() != QDBusMessage::ReplyMessage) {
            std::fprintf(stderr, "%s ya está abierta y no responde: %s\n", qUtf8Printable(nombre), qUtf8Printable(contesta.errorMessage()));
            return 1;
        }
        return 0;
    }

    Ayudante ayudante;
    qmlRegisterSingletonInstance("org.andromeda.cara", 1, 0, "Cara", &ayudante);
    QQmlApplicationEngine motor;
    motor.load(QUrl::fromLocalFile(archivo));
    auto *ventana = motor.rootObjects().isEmpty() ? nullptr : qobject_cast<QQuickWindow *>(motor.rootObjects().constFirst());
    if (!ventana) {
        return 1;
    }
    new Salida(ventana);
    Puerta puerta(ventana, &app);
    sesion.registerVirtualObject(OBJETO, &puerta);
    llamar(ventana, argumento);
    return app.exec();
}

#include "cara.moc"
