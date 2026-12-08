import csv
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import pickle
import uuid


# --- 1. ENUM ---
class Specialization(Enum):
    THERAPIST = "Терапевт"
    SURGEON = "Хірург"
    CARDIOLOGIST = "Кардіолог"
    DENTIST = "Стоматолог"


class AppointmentStatus(Enum):
    SCHEDULED = "Заплановано"
    IN_PROGRESS = "В процесі оформлення"
    COMPLETED = "Завершено"
    CANCELLED = "Скасовано"


# --- 2. БАЗОВІ СУТНОСТІ ТА НАСЛІДУВАННЯ ---
@dataclass
class Person:
    full_name: str
    phone_number: str


@dataclass
class Patient(Person):
    age: int
    patient_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])

    def __post_init__(self):
        if not self.full_name or not self.full_name.strip():
            raise ValueError("ПІБ пацієнта не може бути порожнім!")
        if not self.phone_number or not self.phone_number.strip():
            raise ValueError("Номер телефону не може бути порожнім!")
        if not (0 < self.age <= 130):
            raise ValueError("Вік пацієнта має бути цілим числом від 1 до 130 років!")

    def __str__(self):
        return f"Пацієнт {self.full_name} (ID: {self.patient_id}, {self.age} років, тел: {self.phone_number})"

    def __repr__(self):
        return (
            f"Patient(full_name='{self.full_name}', phone_number='{self.phone_number}', "
            f"age={self.age}, patient_id='{self.patient_id}')"
        )


@dataclass
class Doctor(Person):
    specialization: Specialization
    doctor_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])

    def __str__(self):
        return f"Лікар {self.full_name} — {self.specialization.value} (ID: {self.doctor_id})"


class MedicalRecord:
    def __init__(self, patient: Patient):
        self.patient = patient
        self.history: list["Appointment"] = []

    def add_record(self, appointment: "Appointment"):
        self.history.append(appointment)


# --- 3. ІЄРАРХІЯ ПОСЛУГ ТА ПОЛІМОРФІЗМ ---
class MedicalService:
    def __init__(self, service_name: str, base_price: float):
        if not service_name or not service_name.strip():
            raise ValueError("Назва послуги не може бути порожньою!")
        self.service_name = service_name.strip()
        self.base_price = base_price

    @property
    def base_price(self) -> float:
        return self._base_price

    @base_price.setter
    def base_price(self, value: float):
        if value <= 0:
            raise ValueError("Ціна послуги має бути більшою за 0!")
        self._base_price = float(value)

    def calculate_cost(self) -> float:
        return self.base_price

    def __str__(self):
        return f"Послуга: «{self.service_name}» (Базова ціна: {self.base_price:.2f} грн)"

    def __repr__(self):
        return f"MedicalService(service_name='{self.service_name}', base_price={self.base_price})"

    def __add__(self, other):
        if isinstance(other, MedicalService):
            return self.calculate_cost() + other.calculate_cost()
        raise TypeError("Можна додавати лише об'єкти типу MedicalService")


class Consultation(MedicalService):
    def __init__(self, service_name: str, base_price: float, doctor: Doctor):
        super().__init__(service_name, base_price)
        self.doctor = doctor

    def calculate_cost(self) -> float:
        return self.base_price


class DiagnosticService(MedicalService):
    def __init__(self, service_name: str, base_price: float, equipment_fee: float):
        super().__init__(service_name, base_price)
        if equipment_fee < 0:
            raise ValueError("Апаратний збір не може бути від'ємним!")
        self.equipment_fee = equipment_fee

    def calculate_cost(self) -> float:
        return self.base_price + self.equipment_fee


class Procedure(MedicalService):
    def __init__(self, service_name: str, base_price: float, complexity_multiplier: float):
        super().__init__(service_name, base_price)
        if complexity_multiplier <= 0:
            raise ValueError("Коефіцієнт складності має бути більшим за 0!")
        self.complexity_multiplier = complexity_multiplier

    def calculate_cost(self) -> float:
        return self.base_price * self.complexity_multiplier


# --- 4. ГЕНЕРАТОР ТА КОНТЕКСТНИЙ МЕНЕДЖЕР ---
def doctor_schedule_generator(start_hour: int, end_hour: int):
    """Генератор вільних часових інтервалів лікаря (по 30 хвилин)."""
    for hour in range(start_hour, end_hour):
        yield f"{hour:02d}:00 - {hour:02d}:30"
        yield f"{hour:02d}:30 - {hour + 1:02d}:00"


class Appointment:
    def __init__(
        self,
        patient: Patient,
        service: MedicalService,
        doctor: Doctor | None = None,
        time_slot: str = "Не визначено",
    ):
        self.patient = patient
        self.service = service
        self.doctor = doctor or getattr(service, "doctor", None)
        self.time_slot = time_slot
        self.status = AppointmentStatus.SCHEDULED

    def __str__(self):
        doc_name = self.doctor.full_name if self.doctor else "Не призначено"
        return (
            f"[{self.time_slot}] {self.patient.full_name} -> «{self.service.service_name}» "
            f"(Лікар: {doc_name}) | {self.service.calculate_cost():.2f} грн | Статус: {self.status.value}"
        )


class AppointmentSession:
    def __init__(self, appointment: Appointment):
        self.appointment = appointment

    def __enter__(self):
        print(f"\n[СЕСІЯ] Відкрито режим оформлення запису ({self.appointment.patient.full_name})...")
        self.appointment.status = AppointmentStatus.IN_PROGRESS
        return self.appointment

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            self.appointment.status = AppointmentStatus.SCHEDULED
            print(f"[СЕСІЯ] Запис збережено. Статус оновлено на '{AppointmentStatus.SCHEDULED.value}'.")
        else:
            self.appointment.status = AppointmentStatus.CANCELLED
            print(f"[СЕСІЯ] Виявлено помилку ({exc_type.__name__}). Запис скасовано.")
        return False


# --- 5. КЛАС-МЕНЕДЖЕР (ІТЕРАТОР, PICKLE, CSV) ---
class ClinicManager:
    def __init__(self, data_dir: str = r"D:\Піт 2025\ООП26"):
        self.data_dir = Path(data_dir)
        self._appointments: list[Appointment] = []
        self._medical_records: dict[str, MedicalRecord] = {}
        self.doctors: list[Doctor] = [
            Doctor("Коваленко О.В.", "+380679998877", Specialization.THERAPIST),
            Doctor("Іванов П.С.", "+380501234567", Specialization.CARDIOLOGIST),
            Doctor("Пирогов М.І.", "+380501112233", Specialization.SURGEON),
            Doctor("Мельник А.Р.", "+380934445566", Specialization.DENTIST),
        ]
        self.available_slots: list[str] = list(doctor_schedule_generator(9, 13))

    def add_appointment(self, appointment: Appointment):
        self._appointments.append(appointment)
        pid = appointment.patient.patient_id
        if pid not in self._medical_records:
            self._medical_records[pid] = MedicalRecord(appointment.patient)
        self._medical_records[pid].add_record(appointment)

    def __add__(self, appointment: Appointment):
        if not isinstance(appointment, Appointment):
            raise TypeError("До менеджера можна додавати лише об'єкти Appointment")
        self.add_appointment(appointment)
        final_price = appointment.service.calculate_cost()
        print(f"[МЕНЕДЖЕР] Запис для '{appointment.patient.full_name}' успішно додано. Сума: {final_price:.2f} грн")
        return self

    def __iter__(self):
        future_appts = [appt for appt in self._appointments if appt.status == AppointmentStatus.SCHEDULED]
        sorted_appts = sorted(future_appts, key=lambda appt: appt.service.calculate_cost())
        return iter(sorted_appts)

    def show_all_objects(self):
        print("\n" + "=" * 60)
        print("📋 УСІ ОБ'ЄКТИ СИСТЕМИ РЕЄСТРАТУРИ")
        print("=" * 60)

        print("\n1. ЛІКАРІ КЛІНІКИ:")
        for idx, doc in enumerate(self.doctors, start=1):
            print(f"   {idx}. {doc}")

        print("\n2. ЗАРЕЄСТРОВАНІ ПАЦІЄНТИ ТА МЕДИЧНІ КАРТКИ:")
        if not self._medical_records:
            print("   (Поки що немає зареєстрованих пацієнтів)")
        else:
            for idx, record in enumerate(self._medical_records.values(), start=1):
                print(f"   {idx}. {record.patient} | Прийомів в історії: {len(record.history)}")

        print("\n3. УСІ ЗАПИСИ НА ПРИЙОМ:")
        if not self._appointments:
            print("   (Список прийомів порожній)")
        else:
            for idx, appt in enumerate(self._appointments, start=1):
                print(f"   {idx}. {appt}")
        print("=" * 60)

    def show_future_appointments(self):
        print("\n=== МАЙБУТНІ ПРИЙОМИ (Ітератор: відсортовано за ціною) ===")
        future_list = list(self)
        if not future_list:
            print("Запланованих прийомів наразі немає.")
        else:
            for idx, appt in enumerate(future_list, start=1):
                final_price = appt.service.calculate_cost()
                print(f"{idx}. Час: {appt.time_slot} | Пацієнт: {appt.patient.full_name} [ID: {appt.patient.patient_id}]")
                print(f"   Послуга: {appt.service.service_name} | До сплати: {final_price:.2f} грн")
        print("===========================================================\n")

    def save_to_pickle(self, filename: str = "clinic_state.pkl") -> Path:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        full_path = self.data_dir / filename
        state = {
            "appointments": self._appointments,
            "medical_records": self._medical_records,
            "available_slots": self.available_slots,
            "doctors": self.doctors,
        }
        with open(full_path, mode="wb") as file:
            pickle.dump(state, file)
        print(f"[PICKLE] Стан системи успішно збережено у файл: {full_path}")
        return full_path

    def load_from_pickle(self, filename: str = "clinic_state.pkl") -> bool:
        full_path = self.data_dir / filename
        if not full_path.exists():
            return False
        with open(full_path, mode="rb") as file:
            state = pickle.load(file)
        self._appointments = state.get("appointments", [])
        self._medical_records = state.get("medical_records", {})
        self.available_slots = state.get("available_slots", list(doctor_schedule_generator(9, 13)))
        self.doctors = state.get("doctors", self.doctors)
        print(f"[PICKLE] Попередній стан системи завантажено з файлу: {full_path}")
        return True

    def export_statistics_to_csv(self, filename: str = "clinic_statistics.csv") -> Path:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        full_path = self.data_dir / filename

        with open(full_path, mode="w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["Час", "ID Пацієнта", "Пацієнт", "Телефон", "Послуга", "Лікар", "Вартість (грн)", "Статус"])
            for appt in self._appointments:
                writer.writerow([
                    appt.time_slot,
                    appt.patient.patient_id,
                    appt.patient.full_name,
                    appt.patient.phone_number,
                    appt.service.service_name,
                    appt.doctor.full_name if appt.doctor else "Немає",
                    f"{appt.service.calculate_cost():.2f}",
                    appt.status.value,
                ])
        print(f"[CSV] Статистику відвідувань експортовано у файл: {full_path}")
        return full_path