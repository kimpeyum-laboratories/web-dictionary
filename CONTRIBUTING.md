# Contributing Code
## Coding Style
Please follow these coding standards when writing code.
### Python Style
- All files should be formatted using the black auto-formatter. 
- Unless otherwise specified, follow [PEP 8](https://peps.python.org/pep-0008/).

### HTML Style
- Indentation should be 2 spaces.
- Unless otherwise specified, follow [Django Template style](https://docs.djangoproject.com/en/dev/internals/contributing/writing-code/coding-style/#template-style).

### CSS Style
- Global classes should be generic and cover generic use cases.
- Design system component classes are prefixed with `kpw-` and go in `static/kolkopiw.css`.
- Class names should roughly follow BEM conventions.
- Class properties should be alphabetically ordered, except for `width` and `height` properties which always should be `width` before `height`.

## Working with Templates
Please follow these standards when writing templates.

### Starting with Templates
When creating your template, you should go through the following steps (replace `<my-app>` with your Django app's directory name):

Create your template and place it...
- Under `templates/` for global templates.
- Under `<my-app>/templates/<my-app>/` for `<my-app>` templates.
- Under `templates/partials/` for partial templates or place it under `<my-app>/templates/<my-app>/partials/` for `<my-app>` partial templates.

Reusable templates (reusable components) prefix their filename with an underscore.

Next, create a matching CSS file with the same filename and mirror the template path in your `static/` or `<my-app>/static/<my-app>` directory. *Reusable templates do not get their own CSS file* and instead are styled using `static/base.css` or `<my-app>/static/<my-app>/base.css`.

Finally, create a matching JS file with the same filename (if needed) and mirror the template path in your `static/js/` or `<my-app>/static/<my-app>/js/` directory.

### Embedding JavaScript in Templates
- Always declare the script at the bottom of the template using its static reference.
- Prefer the use of **IIFE** (Immediately Invoked Function Expressions) in JavaScript files.

## Commit Style
In general: keep commit messages short and basic. This will make them quick to read and sort through.

Commit messages should be structured as follows:
```
[type] (scope): [description]
```

### Type
- **chore**: A feature-less change to the codebase.
- **feat**: Adds a new feature to the codebase.
- **fix**: Updates a feature of the codebase.
- **revert**: Reverts to a previous state of the codebase.

For example, a chore can be the *refactoring* or *reformating* of the codebase since it does not alter any core functionality. Another example can be setting up and modifying the *Docker* environment (as long as the codebase behaves the same).

A fix covers improvements as well as patches for a bug in a certain feature of the codebase.

### Scope
This is an optional field. 

It describes which issue number, functionality or file this commit is contributing to. Usually not necessary unless the change is really big and you *MUST* declare its scope.

An example would be:
```
chore (server): migrate to MySQL
```

### Description
It describes in a short sentence the task completed by the changes. In general...

- Always use the imperative verb at the start.
- Avoid writing contractions (write `do not`, not `don't`).
- Avoid long-drawn-out explanations (prefer `for correct deployment` over `so that deployment works correctly`).

A description should be structured roughly as follows:

```
[what] [where] [why]
```

#### What 
Tells people what you changed.

An example:
```
add new header for global layout
```

#### Where 
Tells people where (or *for/to what artifact*) the changes were applied. Can be vague or specific depending on the context.

An example:
```
change layout in header_navbar.html
```

#### Why
Tells people why you made these changes. Usually only required for fixes.

An example:
```
create placeholder image for layout visualization when no image is present
```
