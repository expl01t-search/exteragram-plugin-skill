# Class proxy: real Java subclasses in Python (`extera_utils.classes`)

Use when a Java API needs a subclass (View, Factory, Adapter, BroadcastReceiver),
`super()` calls, overload-specific overrides, Java fields or extra Java methods.
For a plain interface, `dynamic_proxy(...)` / `android_utils.OnClickListener` /
Elyx `gen()` is enough. DexMaker generates a real Java class from the
definition.

```python
from extera_utils.classes import (Base, java_subclass, joverride, joverload, jmethod,
    jMVELmethod, jMVELoverride, jfield, jgetmethod, jsetmethod, jconstructor,
    jpreconstructor, jclassbuilder, PyObj)
```

## Basics

```python
from java.util import ArrayList

@java_subclass(ArrayList)                      # base class, then interfaces...; custom_name="X" (app ≥ 66690)
class CountingList(Base):
    added = jfield("int", default=0)           # real Java field, accessible as attribute

    @joverload("add", ["java.lang.Object"])    # overloaded → explicit signature
    def add_item(self, value):
        self.added += 1
        return super().add_item(value)         # super() uses the PYTHON method name

items = CountingList.new_instance()            # Python peer
items.add("a")                                 # Java calls fall through to the instance
raw = items.java                               # raw Java object for APIs that check type
raw2 = CountingList.new_java_instance()        # raw directly
peer = CountingList.from_java(raw)             # recover peer
CountingList.java_class()                      # generated java.lang.Class
```

* `@joverride()` overrides the Java method named like the Python method; `@joverride("equals")` to map a
  different name; `@joverride("setValue", ["int"])` == `@joverload(...)`.
* `@jmethod("debugLabel", "java.lang.String", ["int"])` adds a new Java method
  (types can be inferred from string annotations).
* Types: primitives `"int"`, `"boolean"`, `"long"`, `"float"`, `"double"`,
  `"byte"`, `"char"`, `"short"`, `"void"`; FQCN strings; `jclass(...)` objects.
* Final classes can't be subclassed. Constructor/overload signatures must match
  real Java ones exactly or class generation fails.
* Bind after definition: `MyCls.bind(FrameLayout, SomeInterface, custom_name="Row")`.

## Constructors

Order: `@jpreconstructor` (may return replacement args) → Java parent ctor →
Python `__init__` → matching `@jconstructor` → `on_post_init(*args)`.

```python
@java_subclass(FrameLayout)
class Card(Base):
    def on_post_init(self, context):
        self.title = TextView(context)          # Python-only attr
        self.addView(self.title)

    @joverride()
    def onMeasure(self, w, h):
        super().onMeasure(w, View.MeasureSpec.makeMeasureSpec(AndroidUtilities.dp(68), View.MeasureSpec.EXACTLY))

card = Card.new_instance(context)                       # Java ctor args
card2 = Card.new_instance(context, init_args=["py"])    # separate Python __init__ args
```

## Hot paths without Python

```python
@java_subclass(SomeFactory)
class Fast(Base):
    shadow = jfield("boolean", default=False, methods=[jgetmethod("isShadow"), jsetmethod("setShadow")])
    isClickable = jMVELoverride(arguments=[], code="return true;")
    label = jMVELmethod(return_type="java.lang.String",
                        arguments=[("v", "int")],
                        code='return "v=" + v;')
```

MVEL context: root = Java instance, `java`, `python`/`py`/`self` (peer), `args`,
`argc`, `arg0…`, named args, and `SUPER_<method>(...)` in overrides.
Getter/setter methods from `jfield` are the fastest.

## Lifetime

* Peer and Java instance keep each other alive while either is referenced.
  On plugin unload objects of its classes are released.
* `obj.jrelease()` detaches early (overrides then behave like the base class);
  override `on_release(self)` for cleanup. After release `from_java` returns `None`.
* Don't store `self.java` (or Java objects holding your bound methods) on the
  peer: that creates a reference cycle until release; read `self.java` when needed.
* `PyObj.create(python_value)` carries Python data through Java (e.g. `UItem.object`).

## Custom settings factory (full Java subclass)

```python
from com.exteragram.messenger.plugins.models import CustomSetting
from org.telegram.ui.Components import UItem

@java_subclass(CustomSetting.Factory)
class RowFactory(Base):
    @joverride()
    def create(self, plugin, setting, args):
        item = UItem.ofFactory(self.java_class())
        item.object = args
        return item
    @joverride()
    def createView(self, context, list_view, current_account, class_guid, resources_provider):
        return Card.new_instance(context).java
    @joverride()
    def bindView(self, view, item, divider, adapter, list_view):
        Card.from_java(view).title.setText(str(item.object))

# on_plugin_load
self.factory = RowFactory.new_java_instance()
UItem.UItemFactory.setup(self.factory)
# create_settings
Custom(factory=self.factory, factory_args="hello")
```

Prefer `SimpleSettingFactory` (see `settings-ui.md`) unless you need this.

## Chaquopy fork object modifiers (any Java object/class, no import)

| Modifier | Effect | Scope |
|---|---|---|
| `JGS` / `JNGS` | prefer / don't prefer `getX()`/`setX()` for `obj.x` (default: prefer) | persistent on object/class |
| `JA` / `JNA` | allow / disallow non-public declared members | persistent |
| `JIR` / `JNIR` | chain returns receiver instead of result (`obj.JIR.a().b()`) | current chain |
| `JS` / `JNS` | safe chain: missing/None → `JNone` (falsy, swallows calls) | current chain |

```python
secret = obj.JA.secretField
title = obj.JS.info.card.title
from java import JNone
if title is JNone: ...
```

Exact overload control still needs reflection (`get_method(...).invoke(obj, 5)`).

## Troubleshooting

* `super()` fails → method not declared with `@joverride`/`@joverload` or wrong signature.
* Overload not called → wrong Java name or arg types (`"int"`, not `"java.lang.Integer"`).
* Field always None → missing `jfield` or incompatible default.
* Generation fails → final base class, wrong ctor/overload signatures.
