/*
    El forro: la tela de adentro de Archivos (Dolphin).

    Dolphin pinta su vista de carpetas de un solo color, y Kvantum solo sabe ponerle un material a
    la ventana entera. Este complemento le pone a esa vista, y a nada más, el material que diga el
    tema: la barra de herramientas, los Lugares y los menús siguen como los pinta el estilo.

    Vive en kf6/overlayicon, la carpeta de complementos que Dolphin abre al enseñar una carpeta. No
    es de los que ponen marcas a los íconos: Dolphin lo carga, ve que no lo es y lo suelta, pero lo
    que cuelga de la aplicación (la clase Forro) se queda hasta que se cierra.

    Cada forro está en andromeda/forros/COLOR/ (en /usr/share o en ~/.local/share), donde COLOR es
    el fondo de las listas del esquema de colores, sin «#». Así se quita solo si se cambia de tema o
    de colores, y lo escrito siempre se lee sobre el material para el que se pensó. forro.ini dice:

        [Vista]
        Material=vista.jpg      un mosaico, al doble de tamaño
        Sombra=55               la que echa el marco sobre él, de 0 a 100
        [Etiqueta]
        Material=etiqueta.jpg   la barrita de abajo, que dice cuántas carpetas hay
        Hilo=#dcc39b            su costura

    SPDX-FileCopyrightText: 2026 Andromeda Linux
    SPDX-License-Identifier: GPL-2.0-or-later
*/

#include <QAbstractScrollArea>
#include <QApplication>
#include <QHash>
#include <QLabel>
#include <QPaintEvent>
#include <QPainter>
#include <QPainterPath>
#include <QPointer>
#include <QSettings>
#include <QStandardPaths>

struct Material {
    QImage imagen; // al doble de tamaño
    QHash<int, QPixmap> hechos; // {escala de la pantalla · 100: mosaico a la medida}

    const QPixmap &para(qreal escala)
    {
        QPixmap &p = hechos[qRound(escala * 100)];
        if (p.isNull() && !imagen.isNull()) {
            p = QPixmap::fromImage(imagen.scaled((QSizeF(imagen.size()) / 2 * escala).toSize(), Qt::IgnoreAspectRatio, Qt::SmoothTransformation));
            p.setDevicePixelRatio(escala);
        }
        return p;
    }
};

struct Pieza {
    Material vista, etiqueta;
    qreal sombra = 0;
    QColor hilo;
};

class Forro : public QObject
{
    Q_OBJECT

public:
    explicit Forro(QObject *duena)
        : QObject(duena)
    {
        duena->installEventFilter(this);
    }

    bool eventFilter(QObject *quien, QEvent *que) override
    {
        if (que->type() != QEvent::Paint || !quien->isWidgetType()) {
            return false;
        }
        auto *w = static_cast<QWidget *>(quien);
        if (esLaVista(w)) {
            pintarVista(w, static_cast<QPaintEvent *>(que)->region());
            return false; // encima van las carpetas
        }
        return w->inherits("DolphinStatusBar") && pintarEtiqueta(w);
    }

private:
    QHash<QRgb, Pieza> m_piezas;

    /** El forro del color que tienen ahora las listas; vacío si no hay ninguno. */
    Pieza &pieza()
    {
        const QColor color = QApplication::palette().color(QPalette::Active, QPalette::Base);
        const auto lista = m_piezas.find(color.rgb());
        if (lista != m_piezas.end()) {
            return *lista;
        }
        Pieza &p = m_piezas[color.rgb()];
        const QString donde = QStandardPaths::locate(QStandardPaths::GenericDataLocation, QStringLiteral("andromeda/forros/%1/forro.ini").arg(color.name().mid(1)));
        if (!donde.isEmpty()) {
            const QSettings dice(donde, QSettings::IniFormat);
            const QString carpeta = donde.left(donde.lastIndexOf(QLatin1Char('/')) + 1);
            const auto imagen = [&](const char *cual) {
                const QString nombre = dice.value(QLatin1String(cual)).toString();
                return nombre.isEmpty() ? QImage() : QImage(carpeta + nombre);
            };
            p.vista.imagen = imagen("Vista/Material");
            p.sombra = qBound(0, dice.value(QStringLiteral("Vista/Sombra")).toInt(), 100) / 100.0;
            p.etiqueta.imagen = imagen("Etiqueta/Material");
            p.hilo = QColor(dice.value(QStringLiteral("Etiqueta/Hilo")).toString());
        }
        return p;
    }

    /** Donde van las carpetas, y no el árbol de la izquierda, que usa la misma pieza de Dolphin. */
    static bool esLaVista(QWidget *w)
    {
        auto *lienzo = qobject_cast<QAbstractScrollArea *>(w->parentWidget());
        if (!lienzo || lienzo->viewport() != w || !lienzo->inherits("KItemListContainerViewport")) {
            return false;
        }
        for (const QWidget *a = lienzo->parentWidget(); a; a = a->parentWidget()) {
            if (a->inherits("DolphinView")) {
                return true;
            }
        }
        return false;
    }

    void pintarVista(QWidget *w, const QRegion &region)
    {
        Pieza &p = pieza();
        const QPixmap &tela = p.vista.para(w->devicePixelRatioF());
        if (tela.isNull()) {
            return;
        }
        QPainter lapiz(w);
        lapiz.setClipRegion(region);
        lapiz.drawTiledPixmap(w->rect(), tela);
        // Con la vista dividida, Dolphin le pone un fondo translúcido a la mitad que no se está usando.
        const QWidget *lienzo = w->parentWidget();
        if (lienzo->palette().color(lienzo->backgroundRole()).alpha() < 255) {
            lapiz.fillRect(w->rect(), QColor(0, 0, 0, 64));
        }
        // El marco queda más alto que la tela, y la luz llega de arriba.
        const QRectF r = w->rect();
        const auto cae = [&](const QRectF &donde, QPointF desde, QPointF hasta, qreal cuanto) {
            QLinearGradient g(desde, hasta);
            for (const qreal t : {0.0, 0.1, 0.25, 0.45, 0.7, 1.0}) {
                QColor negro(0, 0, 0);
                negro.setAlphaF(p.sombra * cuanto * (1 - t) * (1 - t) * (1 - t));
                g.setColorAt(t, negro);
            }
            lapiz.fillRect(donde, g);
        };
        cae(QRectF(r.left(), r.top(), r.width(), 18), r.topLeft(), r.topLeft() + QPointF(0, 18), 1);
        cae(QRectF(r.left(), r.top(), 14, r.height()), r.topLeft(), r.topLeft() + QPointF(14, 0), 0.8);
        cae(QRectF(r.right() - 8, r.top(), 8, r.height()), r.topRight(), r.topRight() - QPointF(8, 0), 0.5);
        cae(QRectF(r.left(), r.bottom() - 6, r.width(), 6), r.bottomLeft(), r.bottomLeft() - QPointF(0, 6), 0.4);
    }

    /** La barrita chica, que flota sobre las carpetas. La ancha no lleva fondo: se queda como está. */
    bool pintarEtiqueta(QWidget *w)
    {
        Pieza &p = pieza();
        if (w->maximumWidth() == QWIDGETSIZE_MAX || p.etiqueta.imagen.isNull()) {
            return false;
        }
        const auto letreros = w->findChildren<QLabel *>();
        const bool dice = std::any_of(letreros.begin(), letreros.end(), [](const QLabel *l) {
            return l->isVisible() && !l->text().isEmpty();
        });
        if (!dice) {
            return true;
        }
        // Asoma por la esquina: dos de sus lados quedan fuera.
        const bool alReves = w->layoutDirection() == Qt::RightToLeft;
        const QRectF r = QRectF(w->rect()).adjusted(alReves ? 0.5 : -12, 0.5, alReves ? 12 : -0.5, 12);
        QPainterPath forma;
        forma.addRoundedRect(r, 7, 7);
        QPainter lapiz(w);
        lapiz.setRenderHint(QPainter::Antialiasing);
        QBrush cuero(p.etiqueta.para(w->devicePixelRatioF()));
        lapiz.fillPath(forma, cuero);
        lapiz.setPen(QPen(QColor(255, 225, 190, 70), 1));
        lapiz.drawRoundedRect(r.adjusted(1, 1, -1, -1), 6, 6);
        lapiz.setPen(QPen(QColor(12, 5, 2, 220), 1));
        lapiz.drawRoundedRect(r, 7, 7);
        if (p.hilo.isValid()) {
            QPen hilo(p.hilo, 1.2, Qt::CustomDashLine, Qt::RoundCap);
            hilo.setDashPattern({3.0, 3.4});
            lapiz.setPen(hilo);
            lapiz.setOpacity(0.72);
            lapiz.drawRoundedRect(r.adjusted(3, 3, -3, -3), 4, 4);
        }
        return true;
    }
};

class Complemento : public QObject
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID "org.andromedalinux.forro")

public:
    explicit Complemento(QObject *padre = nullptr)
        : QObject(padre)
    {
        static QPointer<Forro> puesto;
        if (!puesto && qobject_cast<QApplication *>(QCoreApplication::instance())) {
            puesto = new Forro(QCoreApplication::instance());
        }
    }
};

#include "forro.moc"
