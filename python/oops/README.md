# Python OOP and Decorators — Interview Revision

A small employee management system covering Python OOP, decorators, properties, argument handling and caching. No external dependencies.

## Run

```bash
python employee_management.py
```

## Problem statement

A company employs full-time employees and contractors. Both have an ID and name, but their compensation is calculated differently. Full-time employees receive a base salary plus bonus; contractors receive hours worked multiplied by hourly rate. Employees can be assigned departments. Validate salaries, track employee creation, restrict salary updates through a demonstration role decorator and cache tax calculations.

## 1. OOP fundamentals

| Concept | Meaning | Implementation |
|---|---|---|
| Class | Blueprint for objects | `Employee` |
| Object | Instance of a class | `emp1` |
| Encapsulation | Control access to internal state | `__esalary`, property setter |
| Abstraction | Define a contract without specifying every implementation | `ABC`, `@abstractmethod` |
| Inheritance | Reuse and extend a parent class | `FulltimeEmployee(Employee)` |
| Polymorphism | Same interface, different behavior | `emp.calculate_salary()` |
| Overriding | Subclass replaces inherited method | Both salary implementations |
| Association / aggregation | An object holds a reference to another independent object | Employee and Department |
| Class variable | Shared class-level state | `employee_count` |
| Instance variable | State specific to an object | `self.ename` |

The department relationship is a has-a relationship. More precisely, it is aggregation rather than strict composition because a department is created independently and can be shared. Strict composition implies stronger ownership of the component's lifecycle.

### Constructor and inheritance

```python
class FulltimeEmployee(Employee):
    def __init__(self, eid, ename, esalary, bonus):
        super().__init__(eid, ename, esalary)
        self.bonus = bonus
```

`__init__` initializes an already created object. `super()` delegates to the next class in the method resolution order (MRO), which is Employee here. The contractor passes zero for base salary because its compensation is calculated from hours and rate.

### Abstraction and polymorphism

```python
from abc import ABC, abstractmethod

class Employee(ABC):
    @abstractmethod
    def calculate_salary(self):
        pass
```

An abstract class cannot be instantiated while abstract methods remain unimplemented. Concrete subclasses provide their own implementation. The caller does not need to know which subclass it is using:

```python
for emp in employees:
    print(emp.calculate_salary())
```

Python also supports duck typing: unrelated objects can provide the same interface without sharing a base class. Python does not support traditional signature-based method overloading through multiple definitions of the same name; the last definition replaces earlier ones. Default arguments and `*args` can support flexible calls.

### Encapsulation

- `self.salary`: public by convention.
- `self._salary`: non-public by convention, not enforced.
- `self.__salary`: name-mangled (e.g. `_Employee__salary`), not truly private.

Use properties to provide controlled access rather than relying on name mangling for security.

## 2. Instance, class and static methods

| Method | Implicit argument | Typical use |
|---|---|---|
| Instance method | `self` | Read or update an object |
| `@classmethod` | `cls` | Class state and alternative constructors |
| `@staticmethod` | None | Related utility functions |

```python
@staticmethod
def validate_id(eid):
    return type(eid) is int and eid > 0

@classmethod
def get_employee_count(cls):
    return cls.employee_count
```

Both can be called without an instance. A class method receives the actual calling class, including subclasses; a static method receives no implicit class reference.

An alternative constructor uses `cls` instead of hardcoding the class name:

```python
@classmethod
def from_string(cls, data):
    eid, name, salary, bonus = data.split(',')
    return cls(int(eid), name, float(salary), float(bonus))
```

`Employee.employee_count += 1` explicitly updates the shared base-class counter. The counter tracks creations, not currently live objects.

## 3. Properties and descriptors

A property object intercepts attribute reads, assignments and deletions. It stores references to functions, not the actual salary.

```python
@property
def esalary(self):
    return self.__esalary

@esalary.setter
def esalary(self, value):
    if value < 0:
        raise ValueError('Salary cannot be negative')
    self.__esalary = value
```

- `emp.esalary` calls the getter.
- `emp.esalary = 50000` calls the setter.
- `self.esalary = esalary` inside `__init__` also calls the setter.
- Store the value in `self.__esalary`, not `self.esalary` inside the setter, to avoid recursion.

Where does the setter decorator come from? `@property` is equivalent to `esalary = property(esalary)`. The resulting property object has a built-in `.setter()` method, which returns a new property retaining the getter and adding the setter. No custom setter decorator is needed.

Equivalent implementation without decorator syntax:

```python
class Employee:
    def get_salary(self):
        return self.__esalary

    def set_salary(self, value):
        if value < 0:
            raise ValueError('Salary cannot be negative')
        self.__esalary = value

    esalary = property(get_salary, set_salary)
```

A property is a data descriptor. Python invokes its descriptor methods:

| Operation | Descriptor method | Stored callback |
|---|---|---|
| Read | `__get__` | `fget` |
| Assign | `__set__` | `fset` |
| Delete | `__delete__` | `fdel` |

Inspect callbacks using `Employee.esalary.fget`, `.fset` and `.fdel`. Without a setter, assignment raises AttributeError. A computed property executes each time it is accessed; it is not automatically cached.

## 4. Magic methods and dataclasses

`__str__` provides a human-readable representation. `__repr__` provides a developer-oriented representation. `__eq__` controls equality (`==`); our employees compare by ID. Return `NotImplemented` for unsupported comparison types. Defining equality without a compatible hash generally makes instances unhashable.

```python
from dataclasses import dataclass

@dataclass
class Department:
    did: int
    dname: str
```

Dataclasses generate `__init__`, `__repr__` and `__eq__` by default. `@dataclass(frozen=True)` prevents normal field reassignment. Type annotations do not enforce runtime types by default (unlike validation libraries such as Pydantic). Dataclass is a class decorator.

## 5. Decorators

A decorator takes a function or class and returns a replacement or modified object. Function decorators often wrap the original function to add behavior.

```python
from functools import wraps

def log_execution(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        print(func.__name__)
        return func(*args, **kwargs)
    return wrapper
```

`@log_execution` above a function is equivalent to `func = log_execution(func)`. The decorator runs when the function is defined; the wrapper runs when the decorated function is called. `@wraps` preserves metadata such as name and docstring and exposes `__wrapped__`.

### Decorator with arguments

```python
def repeat(n):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for _ in range(n):
                func(*args, **kwargs)
        return wrapper
    return decorator

@repeat(3)
def greet(name):
    print('Hello', name)
```

`greet('Sam')` prints Hello Sam three times. This demonstration intentionally discards return values.

`greet = repeat(3)(greet)` explains the three function levels:

1. `repeat(n)` captures decorator configuration.
2. `decorator(func)` receives the original function.
3. `wrapper()` implements the behavior when called.

A closure lets the inner function retain access to `n` and `func` even after the outer function returns. The solution uses this same pattern in `@require_role('admin')`.

## 6. *args and **kwargs

```python
def example(*args, **kwargs):
    print(args)
    print(kwargs)

example(10, 20, name='Sam', age=25)
# (10, 20)
# {'name': 'Sam', 'age': 25}
```

`*args` packs positional arguments into a tuple. `**kwargs` packs keyword arguments into a dictionary. At a call site, the operators unpack instead:

```python
def add(a, b):
    return a + b

add(*(10, 20))
add(**{'a': 10, 'b': 20})
```

Both return 30. Decorators pack incoming arguments and unpack them to forward the original call, including `self` for instance methods. The names args and kwargs are conventions; the stars determine behavior.

`def update_salary(employee, salary, *, role)` makes role keyword-only. This is why the demonstration decorator can reliably inspect `kwargs.get('role')`.

## 7. LRU caching

```python
from functools import lru_cache

@lru_cache(maxsize=128)
def calculate_tax(annual_salary):
    return annual_salary * 0.10
```

Repeated calls with the same cache key return the stored result. LRU means Least Recently Used: when the cache is full, the least recently accessed entry is evicted. Arguments must be hashable. Cache entries live in process memory, have no built-in TTL, and are not shared across worker processes like a centralized Redis cache. Use `cache_info()` for statistics and `cache_clear()` to reset. Prefer deterministic functions; avoid caching side effects or results that must always be fresh.

## 8. Quick decorator reference

| Decorator | Purpose |
|---|---|
| `@staticmethod` | No implicit self or cls |
| `@classmethod` | Receives the calling class |
| `@property` | Controlled attribute access |
| `@abstractmethod` | Contract for concrete subclasses |
| `@dataclass` | Generate common class methods |
| `@lru_cache` | Memoize function results |
| `@wraps` | Preserve wrapped function metadata |
| `@log_execution` | Custom logging decorator |
| `@require_role('admin')` | Parameterized decorator |

## 9. Interview self-check

Try answering without looking at the code:

1. Why can't Employee be instantiated directly?
2. Why does a subclass use super()? What is MRO?
3. Where are all four OOP pillars demonstrated?
4. Why use a class method instead of a static method for an alternative constructor?
5. How do class and instance variables differ?
6. What happens when you assign to a property inside __init__?
7. Where does the setter decorator come from? What does a property object store?
8. Why would assigning self.esalary inside its setter cause recursion?
9. How do decorators with and without arguments differ? When does each nested function execute?
10. What is a closure? Why use wraps?
11. What are packing and unpacking? Why do wrappers use args and kwargs?
12. What does a dataclass generate? Does it validate types?
13. How does LRU eviction work? How does it differ from Redis?
14. What is the difference between aggregation and composition?
15. How do __str__, __repr__ and __eq__ differ?

## Scope and simplifications

This is an educational example, not a production payroll system. Tax is a fictional flat 10%. Role checks trust a caller-supplied string and can be bypassed through direct property assignment; real authorization must use a trusted identity and enforce access at the service boundary. Contractor base salary is zero and the salary-update function rejects contractors. Numeric validation is intentionally basic; real payroll should use decimal arithmetic and stronger validation. Employee IDs are validated but not enforced as globally unique. The demo includes assertions and expected failure checks, not a comprehensive test suite.