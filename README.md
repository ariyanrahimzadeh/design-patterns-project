<div align="center">

# Oyun Karakteri Motoru (Game Character Engine)

### EBLG443 Tasarım Kalıpları — Dönem Projesi

[![Canlı Demo](https://img.shields.io/badge/Canl%C4%B1_Demo-Oyna-2e8b57?style=for-the-badge)](https://design-patterns-project.onrender.com/)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask MVC](https://img.shields.io/badge/Flask-MVC-24292f?style=for-the-badge&logo=flask&logoColor=white)
![Unit Tests](https://img.shields.io/badge/Unit_Tests-33_Passing-3b8f58?style=for-the-badge)

</div>

> [!TIP]
> **[Canlı demoyu açın](https://design-patterns-project.onrender.com/)** — Uygulamayı kurmadan tarayıcıda deneyebilirsiniz. Render ücretsiz katmanı kullandığından, ilk ziyarette sunucunun uyanması **20–30 saniye** sürebilir.

## İçindekiler

[Proje Özeti](#proje-özeti) ·
[Kalıp Haritası](#kalıp-haritası) ·
[Tasarım Kalıpları Özeti](#tasarım-kalıpları-özeti) ·
[Mimari Diyagram](#mimari-diyagram) ·
[Öne Çıkan Özellikler](#öne-çıkan-özellikler) ·
[Klasör Yapısı](#klasör-yapısı) ·
[Kurulum ve Çalıştırma](#kurulum-ve-çalıştırma) ·
[Testler](#testler)

## Proje Özeti

Bu proje, bir RPG oyunundaki karakter oluşturma, silah değiştirme, güçlendirme, can takibi ve geri alınabilir savaş eylemlerini modüler bir Python motoru üzerinden ele alır. Factory Method, Strategy, Decorator, Observer, Command ve Adapter kalıpları; MVC düzeniyle Flask web uygulamasına bağlanır. Oyun kuralları yalnızca Python tarafında (`src/` ve `app.py`) çalışır; [`templates/index.html`](templates/index.html) sunum, animasyon ve kullanıcı etkileşiminden sorumlu **View** katmanıdır.

## Kalıp Haritası

| Kategori | Kalıp | Katılımcı Sınıflar | Dosya | Çözülen Problem |
|---|---|---|---|---|
| Yaratımsal (Creational) | **Factory Method** | `CharacterFactory`, `KnightFactory`, `ArcherFactory`, `RogueFactory`, `TrollFactory`, `CharacterFactoryRegistry` | [`src/character_factory.py`](src/character_factory.py) | Seviyeye göre yükleme yapılandırır, kahraman üretimini ve çalışma zamanında sınıf değiştirmeyi yönetir. |
| Davranışsal (Behavioral) | **Strategy** | `WeaponBehavior`, `SwordBehavior`, `KnifeBehavior`, `BowAndArrowBehavior` | [`src/weapons.py`](src/weapons.py) | Silah davranışlarını kapsüller ve çalışma zamanında `set_weapon()` ile değiştirmeyi sağlar. |
| Yapısal (Structural) | **Decorator** | `CharacterDecorator`, `ShieldDecorator`, `MagicAuraDecorator` | [`src/decorators.py`](src/decorators.py) | Karakteri değiştirmeden dayanıklılık ve saldırı güçlendirmelerini dinamik olarak sarar. |
| Davranışsal (Behavioral) | **Observer** | `CharacterObserver`, `HealthHUD`, `WebHealthHUD` | [`src/characters.py`](src/characters.py), [`src/main.py`](src/main.py), [`app.py`](app.py) | HP değişikliklerini CLI ve web HUD gözlemcilerine bildirir. |
| Davranışsal (Behavioral) | **Command** | `Command`, `AttackCommand`, `EquipWeaponCommand`, `ApplyDecoratorCommand`, `CommandInvoker`, `WeaponComboTracker` | [`src/patterns/command.py`](src/patterns/command.py), [`src/engine.py`](src/engine.py) | Saldırıları, ekipman ve güçlendirmeleri geri alınabilir biçimde kaydeder; aynı silahla art arda iki vuruş kritik hasar verir. |
| Yapısal (Structural) | **Adapter** | `LegacySiegeCannon`, `WeaponAdapter`, `ExternalTelemetrySink`, `TelemetryObserverAdapter` | [`src/patterns/adapter.py`](src/patterns/adapter.py) | Eski topçu API'sini Strategy silah sözleşmesine ve harici telemetriyi Observer sözleşmesine uyarlar. |
| Mimari (Compound) | **MVC** | Model: `src/`; Controller: `GameEngine`, `app.py`; View: `templates/index.html` | [`src/engine.py`](src/engine.py), [`app.py`](app.py), [`templates/index.html`](templates/index.html) | Oyun modelini ve kurallarını HTTP kontrol akışından ve arayüz sunumundan ayırır. |

Soyut sözleşmeler Python'ın `abc.ABC` ve `abc.abstractmethod` araçlarıyla açıkça tanımlanmıştır.

## Tasarım Kalıpları Özeti

<details>
<summary><strong>Factory Method</strong> — Karakter üretimi</summary>

`CharacterFactory` üretim sözleşmesini ve seviye bazlı yükleme adımlarını tanımlar. Dört somut fabrika, uygun başlangıç özellikleriyle karakter üretir; `CharacterFactoryRegistry` kahraman seçimini ve çalışma zamanında sınıf değiştirmeyi sağlar.
</details>

<details>
<summary><strong>Strategy</strong> — Değiştirilebilir silah davranışı</summary>

`WeaponBehavior` arayüzü ortak saldırı sözleşmesini belirler. `SwordBehavior`, `KnifeBehavior` ve `BowAndArrowBehavior` bu davranışları uygular; karakterin stratejisi çalışma zamanında değiştirilebilir.
</details>

<details>
<summary><strong>Decorator</strong> — Bileşimle güçlendirme</summary>

`ShieldDecorator`, gelen hasarı **3 vuruş boyunca en fazla 5** olacak şekilde sınırlar. Üçüncü vuruşta kalkan kırılır; `GameEngine` tükenmiş dekoratörü zincirden çıkarır ve kalkan yeniden etkinleştirilebilir. `MagicAuraDecorator`, saldırıya **+10 Fire Damage** ekler; iki dekoratör birlikte ve farklı sıralarda kullanılabilir.
</details>

<details>
<summary><strong>Observer</strong> — HP değişikliği bildirimi</summary>

`CharacterObserver`, güncelleme sözleşmesini tanımlar. `HealthHUD` CLI çıktısını, `WebHealthHUD` ise Flask arayüzündeki canlı HUD olay günlüğünü günceller.
</details>

<details>
<summary><strong>Command</strong> — Savaş geçmişi ve geri alma</summary>

`CommandInvoker`, saldırı, silah değiştirme ve dekoratör işlemlerinin önceki/sonraki durumlarını saklar. `/api/undo` ve `/api/redo` bu durumları deterministik olarak geri yükler; `WeaponComboTracker` aynı silahla art arda ikinci vuruşu kritik hasara dönüştürür.
</details>

<details>
<summary><strong>Adapter</strong> — Eski silah ve telemetri API'leri</summary>

`WeaponAdapter`, uyumsuz `LegacySiegeCannon` API'sini `WeaponBehavior` sözleşmesine; `TelemetryObserverAdapter` ise harici telemetri girişini `CharacterObserver` sözleşmesine dönüştürür.
</details>

## Mimari Diyagram

```mermaid
classDiagram
    class WeaponBehavior {
        <<interface>>
        +use_weapon() str
    }
    class SwordBehavior
    class KnifeBehavior
    class BowAndArrowBehavior
    class ClubBehavior
    WeaponBehavior <|.. SwordBehavior
    WeaponBehavior <|.. KnifeBehavior
    WeaponBehavior <|.. BowAndArrowBehavior
    WeaponBehavior <|.. ClubBehavior

    class CharacterObserver {
        <<interface>>
        +update(character_name, health)
    }
    class HealthHUD
    class WebHealthHUD
    CharacterObserver <|.. HealthHUD
    CharacterObserver <|.. WebHealthHUD

    class CharacterComponent {
        <<abstract>>
        +name
        +role
        +health
        +max_health
        +armor
        +attack(target) AttackResult
        +take_damage(amount)
    }
    class Character
    class Knight
    class Archer
    class Rogue
    class Troll
    CharacterComponent <|.. Character
    Character <|-- Knight
    Character <|-- Archer
    Character <|-- Rogue
    Character <|-- Troll
    Character ..> WeaponBehavior : strategy
    Character --> CharacterObserver : notifies

    class CharacterDecorator {
        <<abstract>>
        #_character
    }
    class ShieldDecorator {
        +remaining_hits
        +is_active
        +take_damage(amount)
    }
    class MagicAuraDecorator {
        +get_attack_damage(target_armor)
    }
    CharacterComponent <|.. CharacterDecorator
    CharacterDecorator o--> CharacterComponent : wraps
    CharacterDecorator <|-- ShieldDecorator
    CharacterDecorator <|-- MagicAuraDecorator

    class CharacterFactory {
        <<abstract>>
        +create_character(name) Character
        +default_weapon() WeaponBehavior
        +spawn_character(name, level, observers) CharacterComponent
    }
    class KnightFactory
    class ArcherFactory
    class RogueFactory
    class TrollFactory
    CharacterFactory <|-- KnightFactory
    CharacterFactory <|-- ArcherFactory
    CharacterFactory <|-- RogueFactory
    CharacterFactory <|-- TrollFactory
    KnightFactory ..> Knight : creates
    ArcherFactory ..> Archer : creates
    RogueFactory ..> Rogue : creates
    TrollFactory ..> Troll : creates
    class CharacterFactoryRegistry {
        +get_factory(role) CharacterFactory
        +available_heroes() list
        +switch_character(current, role, level) CharacterComponent
    }
    CharacterFactoryRegistry --> CharacterFactory : selects
    class GameEngine {
        +get_status()
        +player_attack()
        +enemy_attack()
        +switch_character(role)
        +reset()
    }
    GameEngine --> CharacterFactoryRegistry
    GameEngine --> CharacterObserver : HUD
```

## Öne Çıkan Özellikler

- 🌙 **Dark-fantasy arena:** Fırtınalı gece atmosferi, yıkık kale silüeti ve detaylı boss Troll.
- 🏹 **Farklı saldırılar:** Yakın dövüş animasyonları ve Arthur'u ileri taşımadan uçan yay-ok projectile'ı.
- 🔥 **Canvas VFX:** Particle tabanlı Fire Aura, alevli ok izi ve saldırı efektleri.
- 🛡️ **Dayanıklı kalkan:** Üç vuruşluk koruma, yeniden etkinleştirme ve parçalanma VFX'i.
- 👁️ **Canlı Observer/Pattern günlüğü:** Backend'den gelen HP güncellemeleri ve kalıp olayları.
- 🧙 **Hero Class switcher:** Knight, Archer ve Rogue arasında oyun sırasında geçiş; isim ve HUD gözlemcileri korunur.
- 🏁 **Savaş sonu ekranları:** Yenilgide **“Game Over”**, zaferde **“You saved the town”**; yeni savaş için Play Again/Reset.

## Klasör Yapısı

```text
.
├── app.py
├── requirements.txt
├── README.md
├── src/
│   ├── character_factory.py
│   ├── characters.py
│   ├── decorators.py
│   ├── engine.py
│   ├── main.py
│   ├── patterns/
│   │   ├── __init__.py
│   │   ├── adapter.py
│   │   └── command.py
│   └── weapons.py
├── templates/
│   └── index.html
└── tests/
    ├── __init__.py
    └── test_game.py
```

## Kurulum ve Çalıştırma

Python **3.10 veya üzeri** gereklidir.

```bash
git clone https://github.com/ariyanrahimzadeh/design-patterns-project.git
cd design-patterns-project
```

Bağımlılıkları kurun:

```bash
pip install -r requirements.txt
```

Flask web uygulamasını başlatın ve `http://127.0.0.1:5000` adresini açın:

```bash
python app.py
```

Komut satırı demosu:

```bash
python -m src.main
```

## Testler

Proje, Factory Method doğrulama/seviye ölçekleme, Strategy, Decorator, Observer, Command undo/redo, Adapter ve Flask MVC entegrasyon akışlarını kapsayan deterministik unit testler içerir.

```bash
python -m unittest discover -s tests
```
