import tree_sitter_python as tspython
from tree_sitter import Language, Parser
from typing import List, Dict, Any, Optional

class CodeParser:
    def __init__(self):
        self.language = Language(tspython.language())
        self.parser = Parser(self.language)

    def parse_code(self, code: str) -> Dict[str, Any]:
        tree = self.parser.parse(bytes(code, "utf8"))
        root_node = tree.root_node
        
        results = {
            "classes": self._extract_classes(root_node, code),
            "functions": self._extract_functions(root_node, code),
            "imports": self._extract_imports(root_node, code)
        }
        return results

    def _extract_classes(self, node: Any, code: str) -> List[Dict[str, Any]]:
        query = self.language.query("""
            (class_definition
                name: (identifier) @name
                body: (block) @body) @class
        """)
        captures = query.captures(node)
        
        classes = []
        # Group captures by the @class tag
        current_class = {}
        for n, tag in captures:
            if tag == "class":
                if current_class: classes.append(current_class)
                current_class = {
                    "name": "",
                    "start_line": n.start_point[0] + 1,
                    "end_line": n.end_point[0] + 1,
                    "code": code[n.start_byte:n.end_byte],
                    "methods": self._extract_functions(n, code)
                }
            elif tag == "name":
                current_class["name"] = code[n.start_byte:n.end_byte]
        
        if current_class: classes.append(current_class)
        return classes

    def _extract_functions(self, node: Any, code: str) -> List[Dict[str, Any]]:
        query = self.language.query("""
            (function_definition
                name: (identifier) @name
                parameters: (parameters) @params
                body: (block) @body) @func
        """)
        captures = query.captures(node)
        
        functions = []
        current_func = {}
        for n, tag in captures:
            if tag == "func":
                if current_func: functions.append(current_func)
                current_func = {
                    "name": "",
                    "start_line": n.start_point[0] + 1,
                    "end_line": n.end_point[0] + 1,
                    "code": code[n.start_byte:n.end_byte],
                    "calls": self._extract_calls(n, code)
                }
            elif tag == "name":
                current_func["name"] = code[n.start_byte:n.end_byte]
        
        if current_func: functions.append(current_func)
        return functions

    def _extract_calls(self, node: Any, code: str) -> List[str]:
        query = self.language.query("""
            (call
                function: [
                    (identifier) @name
                    (attribute attribute: (identifier) @name)
                ])
        """)
        captures = query.captures(node)
        return list(set(code[n.start_byte:n.end_byte] for n, tag in captures if tag == "name"))

    def _extract_imports(self, node: Any, code: str) -> List[str]:
        query = self.language.query("""
            [
                (import_statement (dotted_name) @name)
                (import_from_statement module_name: (dotted_name) @name)
            ]
        """)
        captures = query.captures(node)
        return [code[n.start_byte:n.end_byte] for n, tag in captures]

if __name__ == "__main__":
    # Quick test
    test_code = """
class MyClass:
    def __init__(self, val):
        self.val = val
        self.do_something()

    def do_something(self):
        print(self.val)

def top_level_func():
    obj = MyClass(10)
    return obj
"""
    parser = CodeParser()
    import json
    print(json.dumps(parser.parse_code(test_code), indent=2))
