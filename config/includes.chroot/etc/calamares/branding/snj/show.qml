/* Diaporama affiché pendant l'installation de SNJ OS (Calamares, slideshowAPI 2). */
import QtQuick 2.0;
import calamares.slideshow 1.0;

Presentation
{
    id: presentation

    Timer {
        interval: 12000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: presentation.goToNextSlide()
    }

    function onActivate() { }
    function onLeave() { }

    Rectangle {
        anchors.fill: parent
        color: "#000000"
        z: -1
    }

    Slide {
        Column {
            anchors.centerIn: parent
            spacing: 28
            Image {
                source: "welcome.png"
                width: 460; height: 92
                fillMode: Image.PreserveAspectFit
                anchors.horizontalCenter: parent.horizontalCenter
            }
            Text {
                text: "Installation de SNJ OS en cours.<br/>Ça prend quelques minutes, tu peux aller chercher un café."
                color: "#F2F2F2"; font.pixelSize: 16
                horizontalAlignment: Text.AlignHCenter
                width: 560; wrapMode: Text.WordWrap
                anchors.horizontalCenter: parent.horizontalCenter
            }
        }
    }

    Slide {
        Column {
            anchors.centerIn: parent
            spacing: 14
            width: 560
            Text { text: "SNJ Setup"; color: "#D71921"; font.pixelSize: 26; font.bold: true }
            Text {
                text: "Après le redémarrage, ouvre SNJ Setup (bureau ou barre des tâches) : Discord, Spotify, "
                    + "Heroic, Lutris, pilote NVIDIA et mises à jour, en un clic."
                color: "#F2F2F2"; font.pixelSize: 16; width: 560; wrapMode: Text.WordWrap
            }
        }
    }

    Slide {
        Column {
            anchors.centerIn: parent
            spacing: 14
            width: 560
            Text { text: "Jeux"; color: "#D71921"; font.pixelSize: 26; font.bold: true }
            Text {
                text: "Steam est déjà installé, avec Proton pour les jeux Windows. "
                    + "Epic Games et GOG passent par Heroic, dans SNJ Setup."
                color: "#F2F2F2"; font.pixelSize: 16; width: 560; wrapMode: Text.WordWrap
            }
        }
    }

    Slide {
        Column {
            anchors.centerIn: parent
            spacing: 14
            width: 560
            Text { text: "Tools"; color: "#D71921"; font.pixelSize: 26; font.bold: true }
            Text {
                text: "Les outils cyber sont rangés dans le menu, dossier Tools : reconnaissance, web, "
                    + "mots de passe, Wi-Fi, reverse… La boîte Kali complète est dans SNJ Setup."
                color: "#F2F2F2"; font.pixelSize: 16; width: 560; wrapMode: Text.WordWrap
            }
        }
    }

    Slide {
        Column {
            anchors.centerIn: parent
            spacing: 14
            width: 560
            Text { text: "Comme sous Windows"; color: "#D71921"; font.pixelSize: 26; font.bold: true }
            Text {
                text: "Glisse une fenêtre sur un bord pour l'ancrer, Alt+Tab pour passer d'une appli à l'autre, "
                    + "Ctrl+Maj+Échap pour le gestionnaire des tâches."
                color: "#F2F2F2"; font.pixelSize: 16; width: 560; wrapMode: Text.WordWrap
            }
        }
    }
}
