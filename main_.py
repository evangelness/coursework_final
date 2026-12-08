from clinic_models import ( # type: ignore
    Appointment,
    AppointmentSession,
    ClinicManager,
    Consultation,
    DiagnosticService,
    Patient,
    Procedure,
)


def create_new_appointment(manager: ClinicManager):
    """Інтерактивне створення пацієнта та запису на прийом із валідацією."""
    if not manager.available_slots:
        print("\n[УВАГА] Вільні години у лікарів на сьогодні закінчилися!")
        return

    print("\n--- РЕЄСТРАЦІЯ НОВОГО ПАЦІЄНТА ТА ЗАПИС НА ПРИЙОМ ---")
    p_name = input("Введіть ПІБ пацієнта: ").strip()
    p_phone = input("Введіть номер телефону: ").strip()

    # Перевірка числового введення віку (для краш-тесту)
    age_raw = input("Введіть вік пацієнта (ціле число): ").strip()
    try:
        p_age = int(age_raw)
    except ValueError:
        raise ValueError(f"Некоректний вік '{age_raw}': очікувалося ціле число!")

    current_patient = Patient(full_name=p_name, phone_number=p_phone, age=p_age)
    print(f"-> Створено об'єкт: {current_patient}")

    doc_therapist, doc_cardiologist, doc_surgeon, doc_dentist = manager.doctors

    print("\nДоступні медичні послуги:")
    print(" --- Консультації ---")
    print(" [1] Первинна консультація терапевта — 500.00 грн")
    print(" [2] Повторний огляд терапевта та закриття лікарняного — 350.00 грн")
    print(" [3] Консультація кардіолога — 650.00 грн")
    print(" --- Діагностика (базова ціна + апаратний збір) ---")
    print(" [4] ЕКГ та УЗД серця (ЕхоКГ) — 450 + 250 = 700.00 грн")
    print(" [5] 3D-рентген та діагностика ротової порожнини — 300 + 200 = 500.00 грн")
    print(" --- Лікувальні та хірургічні процедури (ціна × коеф. складності) ---")
    print(" [6] Професійна гігієна та лікування карієсу (Стоматолог) — 900 × 1.3 = 1170.00 грн")
    print(" [7] Первинна хірургічна обробка рани / зняття швів — 800 × 1.2 = 960.00 грн")
    print(" [8] Мале амбулаторне хірургічне втручання — 1500 × 1.5 = 2250.00 грн")
    print(" --- Індивідуально ---")
    print(" [9] Індивідуальна консультація (ручне введення назви та ціни)")

    service_choice = input("\nОберіть номер послуги (1–9): ").strip()

    services_menu = {
        "1": (Consultation("Первинна консультація терапевта", 500.0, doc_therapist), doc_therapist),
        "2": (Consultation("Повторний огляд терапевта", 350.0, doc_therapist), doc_therapist),
        "3": (Consultation("Консультація кардіолога", 650.0, doc_cardiologist), doc_cardiologist),
        "4": (DiagnosticService("ЕКГ та УЗД серця (ЕхоКГ)", 450.0, 250.0), doc_cardiologist),
        "5": (DiagnosticService("3D-діагностика ротової порожнини", 300.0, 200.0), doc_dentist),
        "6": (Procedure("Лікування карієсу та гігієна", 900.0, 1.3), doc_dentist),
        "7": (Procedure("Хірургічна обробка рани", 800.0, 1.2), doc_surgeon),
        "8": (Procedure("Мале хірургічне втручання", 1500.0, 1.5), doc_surgeon),
    }

    if service_choice in services_menu:
        current_service, current_doctor = services_menu[service_choice]
    elif service_choice == "9":
        custom_name = input("Введіть назву медичної послуги: ").strip()
        price_raw = input("Введіть вартість послуги (грн): ").strip()
        try:
            custom_price = float(price_raw)
        except ValueError:
            raise ValueError(f"Некоректна ціна '{price_raw}': очікувалося числове значення!")
        current_service = Consultation(custom_name, custom_price, doc_therapist)
        current_doctor = doc_therapist
    else:
        raise ValueError(f"Невірний номер послуги '{service_choice}'. Оберіть число від 1 до 9.")

    print("\n" + "-" * 45)
    print("────୨ৎ──── Доступні віконця лікаря ────୨ৎ────")
    print("-" * 45)
    for idx, slot in enumerate(manager.available_slots, start=1):
        print(f" [{idx}] {slot}")
    print("-" * 45)

    slot_raw = input("Введіть номер слоту для запису: ").strip()
    try:
        slot_choice = int(slot_raw)
    except ValueError:
        raise ValueError(f"Некоректний номер слоту '{slot_raw}': очікувалося ціле число!")

    if not (1 <= slot_choice <= len(manager.available_slots)):
        raise ValueError(f"Слоту під номером {slot_choice} не існує!")

    selected_time = manager.available_slots.pop(slot_choice - 1)
    appt = Appointment(current_patient, current_service, doctor=current_doctor, time_slot=selected_time)

    with AppointmentSession(appt) as session:
        manager += session


def print_main_menu():
    print("\n" + "=" * 56)
    print("🏥 СИСТЕМА РЕЄСТРАТУРИ МЕДИЧНОГО ЗАКЛАДУ — ГОЛОВНЕ МЕНЮ")
    print("=" * 56)
    print(" [1] Вивести всі об'єкти системи (лікарі, пацієнти, прийоми)")
    print(" [2] Показати майбутні прийоми (ітератор за ціною)")
    print(" [3] Додати новий об'єкт (реєстрація пацієнта на прийом)")
    print(" [4] Зберегти стан системи у файл (Pickle)")
    print(" [5] Експортувати статистику відвідувань у CSV")
    print(" [0] Вихід із програми (з попереднім автозбереженням)")
    print("=" * 56)


def main():
    manager = ClinicManager(data_dir=r"D:\Піт 2025\ООП26")
    manager.load_from_pickle()

    while True:
        print_main_menu()
        choice = input("Оберіть дію (0–5): ").strip()

        try:
            match choice:
                case "1":
                    manager.show_all_objects()
                case "2":
                    manager.show_future_appointments()
                case "3":
                    create_new_appointment(manager)
                case "4":
                    manager.save_to_pickle()
                case "5":
                    manager.export_statistics_to_csv()
                case "0":
                    print("\n[ВИХІД] Виконується автозбереження стану системи перед завершенням...")
                    manager.save_to_pickle()
                    print("[ВИХІД] Дані успішно збережено. Роботу програми безпечно завершено!")
                    break
                case _:
                    print(f"\n[ПОПЕРЕДЖЕННЯ] Невідома команда '{choice}'. Оберіть пункт меню від 0 до 5.")
        except ValueError as e:
            print(f"\n[ПОМИЛКА ВАЛІДАЦІЇ] {e}")
            print("-> Операцію скасовано. Повернення до головного меню...")
        except Exception as e:
            print(f"\n[СИСТЕМНА ПОМИЛКА] Виникла непередбачувана помилка: {e}")
            print("-> Програма продовжує роботу. Повернення до головного меню...")


if __name__ == "__main__":
    main()