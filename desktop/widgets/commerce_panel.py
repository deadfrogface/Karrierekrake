"""Offline license import and explicit browser handoff; no merchant credentials."""
from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from PySide6.QtCore import Qt, QUrl, Signal, QTimer
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QApplication, QCheckBox, QFileDialog, QGroupBox, QHBoxLayout, QInputDialog, QLabel,
                               QLineEdit, QMessageBox, QPushButton, QVBoxLayout)
from core.commercial import mobile_offer, sponsors, trial
from core.commercial.device_id import device_code
from core.commercial.license_file import current_license, import_license, import_license_key, license_path
from core.commercial.release_policy import load_policy, public_url
from desktop.widgets.confirm_dialog import confirm_action


class CommercePanel(QGroupBox):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__('Lizenz und Partnerhinweise', parent)
        layout = QVBoxLayout(self)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        device_row = QHBoxLayout()
        self.device_label = QLabel('Gerätecode für deine Lizenz:')
        self.device_code = QLineEdit(device_code())
        self.device_code.setReadOnly(True)
        self.device_code.setAccessibleName('Gerätecode')
        self.copy_device_button = QPushButton('Kopieren')
        self.copy_device_button.clicked.connect(self.copy_device_code)
        device_row.addWidget(self.device_label)
        device_row.addWidget(self.device_code, 1)
        device_row.addWidget(self.copy_device_button)
        layout.addLayout(device_row)
        self.key_button = QPushButton('Lizenzschlüssel eingeben …')
        self.key_button.clicked.connect(self.enter_key)
        layout.addWidget(self.key_button)
        self.import_button = QPushButton('Signierte Lizenzdatei importieren …')
        self.import_button.clicked.connect(self.import_file)
        layout.addWidget(self.import_button)
        self.remove_button = QPushButton('Lokale Lizenz entfernen …')
        self.remove_button.clicked.connect(self.remove_file)
        layout.addWidget(self.remove_button)
        # Nur sichtbar mit gültiger Vollversion: Code für die Handy-App beim Support anfragen (keine Schlüssel im Code).
        self.mobile_button = QPushButton('Handy-App kostenlos …')  # TODO(Text)
        self.mobile_button.setToolTip('Käufer der Desktop-Version bekommen die Handy-App (Google Play) kostenlos. '
                                      'Öffnet eine vorbereitete E-Mail an den Support.')  # TODO(Text)
        self.mobile_button.clicked.connect(self.request_mobile_code)
        self.mobile_button.hide()
        layout.addWidget(self.mobile_button)
        # Kauf über das Store-Add-on „Vollversion“: öffnet nur die Store-Seite, die App sieht keine Zahlungsdaten.
        self.store_button = QPushButton('Vollversion im Microsoft Store …')  # TODO(Text)
        self.store_button.clicked.connect(self.open_store)
        self.store_button.hide()
        layout.addWidget(self.store_button)
        self.links = {}
        for name, label in [('checkout_url', 'Angebot und Preis ansehen'),
                            ('customer_portal_url', 'Rechnungen und Zahlungsdaten verwalten'),
                            ('cancellation_url', 'Verträge hier kündigen'),
                            ('withdrawal_url', 'Vertrag widerrufen'),
                            ('terms_url', 'Vertragsbedingungen ansehen'),
                            ('privacy_url', 'Datenschutzinformationen ansehen')]:
            button = QPushButton(label)
            button.clicked.connect(lambda checked=False, key=name: self.open_link(key))
            self.links[name] = button
            layout.addWidget(button)
        self.ads = QCheckBox('Lokalen Partnerhinweis anzeigen (freiwillig, ohne Tracking)')
        self.ads.setAccessibleDescription('Keine Verbindung zum Werbepartner, solange du dessen Website nicht selbst öffnest. Jederzeit abwählbar.')
        self.ads.toggled.connect(self.change_consent)
        layout.addWidget(self.ads)
        self.refresh()
        self.refresh_timer = QTimer(self)
        self.refresh_timer.setInterval(60_000)
        self.refresh_timer.timeout.connect(self.refresh)
        self.refresh_timer.start()

    def refresh(self):
        try:
            policy = load_policy()
        except (OSError, ValueError, TypeError):
            policy = {}
        license = current_license(policy=policy) if policy else None
        if license:
            if license.get('expires_at'):
                end = 'gültig bis ' + datetime.fromtimestamp(license['expires_at'], timezone.utc).strftime('%d.%m.%Y')
            else:
                end = 'unbefristet'
            features = ', '.join(license['features']) or 'Keine Premiumberechtigung'
            mode = 'Testlizenz (keine Produktivfreischaltung)' if policy.get('environment') == 'sandbox' else 'Lizenz'
            bound = ' · an dieses Gerät gebunden' if license.get('devices') else ''
            self.status.setText(f'{mode} · {end}{bound}\n{features}')
        else:
            self.status.setText('Kostenlose lokale Basis aktiv. Keine gültige Premiumlizenz installiert.')
        trial_state = trial.status()
        if trial_state.active:
            # TODO(Text): Hinweis zum Gratis-Test.
            self.status.setText(self.status.text() + '\n' + f'Gratis-Test: noch {trial_state.left} von '
                                f'{trial_state.limit} Bewerbungen selbst absenden.')
        self.remove_button.setEnabled(license_path().exists())
        self._license, self._policy = license, policy
        self.mobile_button.setVisible(mobile_offer.eligible(license))
        self.store_button.setVisible(bool(policy.get('sales_enabled') and self._store_url()))
        for name, button in self.links.items():
            enabled = bool(policy.get(name))
            if name == 'checkout_url':
                enabled = enabled and policy.get('sales_enabled') is True
            button.setEnabled(enabled)
        value = sponsors.campaign()
        self.ads.blockSignals(True)
        self.ads.setEnabled(value is not None)
        self.ads.setChecked(bool(value and sponsors.consented(value)))
        self.ads.blockSignals(False)

    def _store_url(self):
        from core.commercial.store_license import store_page_url
        return store_page_url(str((getattr(self, '_policy', None) or {}).get('store_addon_id') or ''))

    def open_store(self):
        url = self._store_url()
        if url:
            QDesktopServices.openUrl(QUrl(url))

    def copy_device_code(self):
        QApplication.clipboard().setText(self.device_code.text())
        self.copy_device_button.setText('Kopiert ✓')
        QTimer.singleShot(2000, lambda: self.copy_device_button.setText('Kopieren'))

    def enter_key(self):
        text, ok = QInputDialog.getMultiLineText(
            self, 'Lizenzschlüssel eingeben',
            'Füge den Lizenzschlüssel ein, den du nach dem Kauf erhalten hast (beginnt mit „KKL1.“).')
        if not ok or not text.strip():
            return
        try:
            import_license_key(text)
        except (OSError, ValueError, TypeError):
            QMessageBox.warning(self, 'Lizenz nicht übernommen',
                                'Der Schlüssel ist ungültig, abgelaufen oder für ein anderes Gerät ausgestellt. '
                                f'Dein Gerätecode: {self.device_code.text()}. Deine bisherige Lizenz bleibt erhalten.')
            return
        self.refresh(); self.changed.emit()

    def import_file(self):
        filename, _ = QFileDialog.getOpenFileName(self, 'Lizenz importieren', '', 'Lizenzdatei (*.json)')
        if not filename:
            return
        try:
            import_license(Path(filename))
        except (OSError, ValueError, TypeError):
            QMessageBox.warning(self, 'Lizenz nicht übernommen', 'Signatur, Gültigkeitszeitraum oder Lizenzstand ist ungültig. Deine bisherige Lizenz bleibt erhalten.')
            return
        self.refresh(); self.changed.emit()

    def request_mobile_code(self):
        license = getattr(self, '_license', None)
        if not mobile_offer.eligible(license):
            return
        # TODO(Text): Dialogtexte.
        order, ok = QInputDialog.getText(
            self, 'Handy-App kostenlos',
            'Als Käufer der Desktop-Version bekommst du die Handy-App kostenlos: Der Support schickt dir einen '
            'Google-Play-Code.\n\nBestellnummer aus der Kaufbestätigung (optional, sonst Beleg an die Mail hängen):')
        if not ok:
            return
        address = mobile_offer.support_email(getattr(self, '_policy', None))
        url = mobile_offer.request_mailto(address, license_id=str(license.get('license_id') or ''),
                                          order_number=order, source='desktop')
        if not address:
            QMessageBox.information(self, 'Handy-App kostenlos',
                                    'Die Support-Adresse ist noch nicht eingetragen. Die Mail öffnet sich ohne '
                                    'Empfänger.')  # TODO(Text): Support-Adresse in config/commercial_release.json
        if not QDesktopServices.openUrl(QUrl(url)):
            QMessageBox.warning(self, 'Handy-App kostenlos', 'Das E-Mail-Programm konnte nicht geöffnet werden.')

    def remove_file(self):
        if not confirm_action(self, 'Lokale Lizenz entfernen', 'Die kostenlose Basis bleibt nutzbar. Ein bestehender Vertrag wird dadurch nicht gekündigt.', confirm_text='Lizenz entfernen'):
            return
        try:
            license_path().unlink(missing_ok=True)
        except OSError:
            QMessageBox.warning(self, 'Lizenz', 'Die lokale Lizenz konnte nicht entfernt werden.')
        self.refresh(); self.changed.emit()

    def open_link(self, name):
        try:
            policy = load_policy()
            if name == 'checkout_url' and policy.get('sales_enabled') is not True:
                return
            url = public_url(policy[name])
        except (KeyError, OSError, ValueError, TypeError):
            QMessageBox.warning(self, 'Verbindung', 'Dieser Anbieterweg ist noch nicht eingerichtet.')
            return
        if confirm_action(self, 'Externe Anbieterwebsite', 'Im Browser wird die eingerichtete Anbieterwebsite geöffnet. Erst dort führst du eine Bestellung, Verwaltung oder Kündigung aus.', confirm_text='Website öffnen'):
            if not QDesktopServices.openUrl(QUrl(url)):
                QMessageBox.warning(self, 'Verbindung', 'Der Browser konnte nicht geöffnet werden.')

    def change_consent(self, allowed):
        try:
            sponsors.set_consent(allowed)
        except (OSError, ValueError):
            QMessageBox.warning(self, 'Partnerhinweis', 'Die Einstellung konnte nicht gespeichert werden.')
        self.refresh(); self.changed.emit()


class SponsorBanner(QGroupBox):
    def __init__(self, parent=None):
        super().__init__('Anzeige', parent)
        layout = QVBoxLayout(self)
        self.text = QLabel()
        self.text.setTextFormat(Qt.TextFormat.PlainText)
        self.text.setWordWrap(True)
        layout.addWidget(self.text)
        self.button = QPushButton('Website des Werbepartners öffnen …')
        self.button.clicked.connect(self.open_partner)
        layout.addWidget(self.button)
        self.refresh()
        self.refresh_timer = QTimer(self)
        self.refresh_timer.setInterval(60_000)
        self.refresh_timer.timeout.connect(self.refresh)
        self.refresh_timer.start()

    def refresh(self):
        value = sponsors.visible_campaign()
        self.setVisible(value is not None)
        if value:
            self.text.setText(f"{value['advertiser']} · {value['title']}\n{value['body']}")

    def open_partner(self):
        value = sponsors.visible_campaign()
        if value and confirm_action(self, 'Werbepartner besuchen', 'Beim Öffnen der externen Website gelten die Datenschutzinformationen des Werbepartners.', confirm_text='Website öffnen'):
            QDesktopServices.openUrl(QUrl(public_url(value['url'])))
