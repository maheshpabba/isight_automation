import os
import importlib
import inspect  
import logging

for filename in os.listdir(os.path.dirname(__file__)):
    if filename.endswith(".py") and filename != "__init__.py":
        module_name = filename[:-3]
        try:
            module = importlib.import_module(f".{module_name}", __package__)

            for name, obj in module.__dict__.items():
                if (inspect.isclass(obj) or inspect.isfunction(obj)) and obj.__module__ == module.__name__:  # Crucial check!
                    globals()[name] = obj
                    # print(f"Imported {name} from {module_name}")

        except ImportError as e:
            logging.error(f"Error importing {module_name}: {e}")
        except Exception as e:
            logging.error(f"Error processing {module_name}: {e}")