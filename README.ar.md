<p align="center">
  <img src="logo.svg" alt="شعار Specwright" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>مواصفات يبني منها وكيل البرمجة، متفق عليها معك أولًا.</strong><br />
  سبع مهارات لوكيل البرمجة. كل شيء ملف Markdown في مستودعك.
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <a href="README.hi.md">हिन्दी</a> · <strong>العربية</strong> · <a href="README.pt-BR.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.ja.md">日本語</a> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <img src="docs/diagrams/traditional-vs-specwright.svg" alt="طريقتان للبناء. الطريقة المعتادة: فكرة، اجتماعات ومحادثة، تذكرة، الوكيل يخمّن، المراجعة تكشف النواقص، إعادة العمل من التذكرة. مع Specwright: فكرة، محادثة تحسم الأسئلة، ميزة تعتمدها أنت، مهام، خطط جلسات، الوكيل يبني ويُتحقق من العمل وفق المعايير." width="920" />
</p>

## عرض توضيحي

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## لماذا

- **وكيل البرمجة يبني ما يخمّنه.** حين يكون الطلب رسالة في محادثة، تُملأ الثغرات في الكود ولا تكتشفها إلا في المراجعة.
- **المواصفات التي تعيش في محادثة تضيع في اليوم التالي.** الجلسة التالية، أو الشخص التالي، يبدأ من جديد.
- **لا أحد يعرف ما الذي اتُّفق عليه.** التذكرة تقول ما أراده أحدهم، لا ما اعتمدته أنت.

يطرح Specwright الأسئلة أولًا، ويكتب الإجابات في ميزة لها معايير قبول ومهام، ويربط اعتمادك بالنص الدقيق. يبني وكيلك على ذلك جلسةً بعد جلسة، ويُفحص العمل وفق المعايير نفسها.

## متى تستخدمه

| لديك | يعطيك Specwright |
| --- | --- |
| فكرة منتج جديد | محادثة قصيرة، وموجز توافق عليه، وميزات مقسّمة على مراحل |
| ميزة تضيفها إلى مستودع قائم | ما يفعله الكود اليوم، ثم التغيير بوصفه ميزة |
| تغيير في شيء مبني بالفعل | طلب تغيير على الميزة نفسها، بمهامه الخاصة |
| عمل تسلّمه إلى وكلاء البرمجة | خطط جلسات وموجّهات، لكل منها فحوصه |
| فريق يعمل على Jira أو GitHub أو GitLab | الميزات والمهام المعتمدة، تُنشر فقط عندما تطلب |

لا حاجة إليه لإصلاح من سطر واحد: اطلبه من وكيلك مباشرة.

## أين يعمل

- **في مستودعك،** داخل `.specwright/`. Markdown بسيط يمكنك قراءته ومقارنته وإيداعه.
- **داخل وكيل البرمجة:** Claude Code وCodex وCursor وGemini CLI وGitHub Copilot وغيرها؛ يسألك المثبّت عن أيها.
- **على جهازك:** وحدة التحكم صفحة محلية، ولا تكتب الأدوات إلى Jira أو GitHub أو GitLab إلا عندما تنشر.

## كيف

### التثبيت

```sh
# macOS وLinux
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1 | iex
```

```sh
# Skills CLI (Node)
npx skills add jonaskahn/specwright -g
```

تسأل أدوات التثبيت عن الوكلاء الذين تريد إعدادهم، لكل المشاريع افتراضيًا (`--project` / `-Project` للمشروع الحالي). أعد تشغيلها لتحديث المهارات. تحتاج المهارات إلى Python 3.10+ وGit دون أي حزم؛ وتحتاج وحدة التحكم إلى Node 24+. المزيد في [خيارات التثبيت](docs/install.md).

### البداية

في مستودعك، اطلب من وكيل البرمجة:

```text
start a spec for the refunds flow
```

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="مثال محادثة من فكرة استرداد الأموال إلى ميزات معتمدة" width="920" />
</p>

### كل يوم

تابع الحديث، أو استدعِ مهارة باسمها (`/sw-start`، `/sw-craft`، …):

| تقول | ما يحدث |
| --- | --- |
| `continue` | يستأنف من حيث توقف العمل ويتوقف مجددًا عند قراراتك |
| `accept FEAT-001` | يربط اعتمادك بالنص الدقيق؛ أي تعديل لاحق يطلب الاعتماد من جديد |
| `change FEAT-001: allow refunds up to 30 days` | يعدّل في مكانه، أو يفتح طلب تغيير إذا كان العمل قد بدأ |
| `draw FEAT-001` | مخطط للميزة بأسلوب مشروعك |
| `explain FEAT-001` | أين وصلت، وما الناقص، وإلى أين يصل التغيير |
| `plan FEAT-001` | جلسات برمجة، لكل منها موجّه لوكيلك |
| `verify FEAT-001` | يفحص الكود المبني وفق تعريف الإنجاز |
| `open the console` | صفحة محلية للتصفح والإجابة عن الأسئلة والاعتماد |
| `publish FEAT-001 to Jira` | تشغيل تجريبي أولًا، ثم النشر الذي تؤكده |

عندما تجهز الخطة، أعطِ `plans/prompts/SESSION-1.md` لوكيلك، جلسة واحدة في كل مرة. شغّل `verify FEAT-001` عند اكتمال الكود.

### للبشر أم للوكلاء

`audience: fusion` (الافتراضي) يكتب لك ولفريقك وللوكيل. `audience: agents` يحتفظ بكل سؤال وكل اعتماد، ويكتب أقل للبشر: لا وحدة تحكم، ولا نشر إلى المتتبع، ومخططات فقط عندما تطلبها.

## المهارات السبع

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="دورة حياة الميزة من التشكيل والمواصفة إلى الاعتماد والتخطيط والنشر الاختياري" width="920" />
</p>

| المهارة | ما تفعله |
| --- | --- |
| `sw-start` | تُعدّ `.specwright/`، وتحفظ إعداداتك، وتستأنف العمل (`continue`، `resume REF:FEAT-004`). |
| `sw-craft` | تستورد المصادر، وتشكّل الفكرة، وتقسّمها إلى ميزات، وتكتب المعايير والمهام، وترسم المخططات، وتدير المراجعة. |
| `sw-forge` | تخطط لجلسة البرمجة التالية، وتسجل التقدم، وتتحقق من الاكتمال. |
| `sw-ship` | تنشر إلى Jira أو GitHub أو GitLab، فقط عند الطلب، بعد تشغيل تجريبي تؤكده. |
| `sw-view` | وحدة تحكم محلية على `http://127.0.0.1:4173`: تصفّح، أجب عن الأسئلة، اعتمد، أكّد المهام. |
| `sw-proof` | حالات اختبار يدوية (CSV أو JSON) من الميزات المعتمدة، فقط عند الطلب. |
| `sw-explain` | إجابات للقراءة فقط عن ماذا ولماذا وماذا لو لأي عنصر: الحالة، والخطوة التالية، وما الناقص. |

## مساحة العمل

```text
your-repo/.specwright/
├── INDEX.md                         # اللوحة والخطوات التالية
├── inputs/                          # المصادر والأصول واللقطات المستوردة
├── analysis/                        # خريطة المصادر وموجزات الأفكار والمخططات المشتركة
├── design/                          # مجموعة تصميم المشروع
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # المواصفة والمهام والأدلة
│   ├── plans/                       # خطط الجلسات والموجّهات
│   ├── review/                      # سجلات المراجعة
│   └── diagrams/                    # مخططات الميزة
├── records/                         # الأسئلة المفتوحة والقرارات والتغييرات
└── .metadata/                       # READ-FIRST.md؛ الملفات المولّدة وملفات التشغيل (مُتجاهلة)
```

مساحة العمل متعددة المشاريع تحتفظ بشجرة لكل مشروع تحت `.specwright/projects/<SCOPE>/`؛ وتربط بينها مراجع مثل `API:FEAT-003`.

## الإعدادات

قلها بكلماتك (`make the process light`، `lock the stack`، `keep the spec local`) أو شغّل `workspace.py governance set <key> <value>`:

- `depth`: `light` (محادثة أقصر) أو `full` (كل مجالات الأسئلة).
- `flow`: تسليم `auto` أو `guided` أو `step`.
- `session`: موجّهات برمجة `small` أو `medium` أو `large`.
- `parallel`: `auto` أو `on` أو `off`.
- `audience`: `fusion` أو `agents`.

التوقيع الرسمي اختياري دائمًا. نقاط حفظ المواصفة: `checkpoint.py mode --set push|commit|off` (الافتراضي `push`).

[التثبيت](docs/install.md) · [الأمان](docs/security.md) ·
[الأعراف](docs/conventions.md) · [المصادر](docs/sources.md) ·
[المسرد](docs/glossary.md) · [التطوير](docs/develop.md) · رخصة MIT، انظر [LICENSE](LICENSE) و[NOTICE](NOTICE).
