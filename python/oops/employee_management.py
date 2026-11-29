"""Python OOP revision exercise; standard library only."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from functools import wraps, lru_cache


def log_execution(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        print(f"Executing {func.__name__}")
        return func(*args, **kwargs)
    return wrapper


def require_role(required_role):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if kwargs.get("role") != required_role:
                raise PermissionError("Access denied")
            return func(*args, **kwargs)
        return wrapper
    return decorator


@dataclass
class Department:
    did: int
    dname: str


class Employee(ABC):
    employee_count = 0

    def __init__(self, eid, ename, esalary):
        if not self.validate_id(eid):
            raise ValueError("Invalid employee ID")
        self.eid = eid
        self.ename = ename
        self.esalary = esalary  # invokes setter
        self.department = None
        Employee.employee_count += 1

    @property
    def esalary(self):
        return self.__esalary

    @esalary.setter
    def esalary(self, value):
        if value < 0:
            raise ValueError("Salary cannot be negative")
        self.__esalary = value

    @abstractmethod
    def calculate_salary(self):
        pass

    @staticmethod
    def validate_id(eid):
        return type(eid) is int and eid > 0

    @classmethod
    def get_employee_count(cls):
        return cls.employee_count

    def assign_department(self, department):
        self.department = department

    def __str__(self):
        return f"Employee: {self.eid}, {self.ename}"

    def __eq__(self, other):
        if not isinstance(other, Employee):
            return NotImplemented
        return self.eid == other.eid


class FulltimeEmployee(Employee):
    def __init__(self, eid, ename, esalary, bonus):
        if bonus < 0:
            raise ValueError("Bonus cannot be negative")
        super().__init__(eid, ename, esalary)
        self.bonus = bonus

    @log_execution
    def calculate_salary(self):
        return self.esalary + self.bonus

    @classmethod
    def from_string(cls, data):
        eid, ename, salary, bonus = data.split(",")
        return cls(int(eid), ename, float(salary), float(bonus))


class ContractEmployee(Employee):
    def __init__(self, eid, ename, hours_worked, hourly_rate):
        if hours_worked < 0 or hourly_rate < 0:
            raise ValueError("Hours and rate cannot be negative")
        super().__init__(eid, ename, 0)
        self.hours_worked = hours_worked
        self.hourly_rate = hourly_rate

    @log_execution
    def calculate_salary(self):
        return self.hours_worked * self.hourly_rate


@lru_cache(maxsize=128)
def calculate_tax(annual_salary):
    print("Calculating tax...")
    return annual_salary * 0.10


@require_role("admin")
def update_salary(employee, salary, *, role):
    # Contractors are paid by hours and rate, not base salary.
    if not isinstance(employee, FulltimeEmployee):
        raise TypeError("Only full-time base salaries can be updated here")
    employee.esalary = salary


if __name__ == "__main__":
    emp1 = FulltimeEmployee(101, "Sam", 50000, 5000)
    emp2 = ContractEmployee(102, "John", 160, 500)
    emp3 = FulltimeEmployee.from_string("103,Alex,60000,10000")
    emp1.assign_department(Department(1, "Engineering"))
    print(emp1.department)
    assert Employee.validate_id(101)
    assert Employee.get_employee_count() == 3
    assert emp1.esalary == 50000
    emp1.esalary = 55000
    for emp in (emp1, emp2, emp3):
        print(emp, emp.calculate_salary())
    assert emp1.calculate_salary() == 60000
    assert emp2.calculate_salary() == 80000
    assert emp3.calculate_salary() == 70000
    assert emp1 != emp2
    update_salary(emp1, 70000, role="admin")
    assert emp1.esalary == 70000
    for operation in (
        lambda: setattr(emp1, "esalary", -1),
        lambda: update_salary(emp1, 1, role="guest"),
        lambda: Employee(104, "Test", 100),
        lambda: update_salary(emp2, 1, role="admin"),
    ):
        try:
            operation()
        except (ValueError, PermissionError, TypeError) as exc:
            print(type(exc).__name__, exc)
        else:
            raise AssertionError("Expected operation to fail")
    calculate_tax.cache_clear()
    assert calculate_tax(840000) == calculate_tax(840000) == 84000
    assert calculate_tax.cache_info().hits == 1
    print(calculate_tax.cache_info())
    print("All checks passed.")