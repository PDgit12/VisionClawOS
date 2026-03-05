import inspect
import google.adk

print("AGENT METHODS:")
print(dir(google.adk.Agent))

try:
    print(inspect.getdoc(google.adk.Agent.__init__))
except Exception as e:
    pass

