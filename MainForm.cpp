#include "MainForm.h"

using namespace System::Globalization;

namespace
{
    Color Background() { return Color::FromArgb(243, 246, 251); }
    Color Ink() { return Color::FromArgb(24, 38, 63); }
    Color Muted() { return Color::FromArgb(73, 89, 113); }
    Color Blue() { return Color::FromArgb(40, 88, 203); }
    Color Border() { return Color::FromArgb(218, 227, 239); }

    Label^ MakeLabel(String^ text, float size, Color color, bool bold)
    {
        Label^ label = gcnew Label();
        label->Text = text;
        label->ForeColor = color;
        label->Font = gcnew System::Drawing::Font(
            L"Segoe UI", size, bold ? FontStyle::Bold : FontStyle::Regular);
        label->TextAlign = ContentAlignment::MiddleLeft;
        label->Dock = DockStyle::Fill;
        label->Margin = System::Windows::Forms::Padding(0);
        return label;
    }

    Button^ MakeButton(String^ text, int width, bool primary)
    {
        Button^ button = gcnew Button();
        button->Text = text;
        button->Size = System::Drawing::Size(width, 34);
        button->FlatStyle = FlatStyle::Flat;
        button->FlatAppearance->BorderColor = primary ? Blue() : Border();
        button->BackColor = primary ? Blue() : Color::White;
        button->ForeColor = primary ? Color::White : Ink();
        button->UseVisualStyleBackColor = false;
        button->Margin = System::Windows::Forms::Padding(0, 0, 8, 0);
        return button;
    }

    TableLayoutPanel^ Stack()
    {
        TableLayoutPanel^ panel = gcnew TableLayoutPanel();
        panel->Dock = DockStyle::Fill;
        panel->Margin = System::Windows::Forms::Padding(0);
        panel->ColumnCount = 1;
        panel->ColumnStyles->Add(gcnew ColumnStyle(SizeType::Percent, 100));
        return panel;
    }

    void AddMetric(TableLayoutPanel^ header, int column, String^ title, Label^ value)
    {
        TableLayoutPanel^ box = Stack();
        box->Dock = DockStyle::None;
        box->Anchor = AnchorStyles::Left | AnchorStyles::Right;
        box->Height = 78;
        box->Margin = System::Windows::Forms::Padding(8, 0, 0, 0);
        box->Padding = System::Windows::Forms::Padding(14, 8, 10, 8);
        box->BackColor = Color::White;
        box->RowCount = 2;
        box->RowStyles->Add(gcnew RowStyle(SizeType::Absolute, 23));
        box->RowStyles->Add(gcnew RowStyle(SizeType::Percent, 100));
        box->Controls->Add(MakeLabel(title, 9, Muted(), false), 0, 0);
        box->Controls->Add(value, 0, 1);
        header->Controls->Add(box, column, 0);
    }

    TableLayoutPanel^ ToolbarField(String^ title, Control^ field, int width)
    {
        TableLayoutPanel^ box = Stack();
        box->Dock = DockStyle::None;
        box->Size = System::Drawing::Size(width, 56);
        box->Margin = System::Windows::Forms::Padding(0, 0, 12, 0);
        box->RowCount = 2;
        box->RowStyles->Add(gcnew RowStyle(SizeType::Absolute, 20));
        box->RowStyles->Add(gcnew RowStyle(SizeType::Percent, 100));
        box->Controls->Add(MakeLabel(title, 9, Muted(), true), 0, 0);
        field->Dock = DockStyle::Fill;
        field->Margin = System::Windows::Forms::Padding(0, 3, 0, 0);
        box->Controls->Add(field, 0, 1);
        return box;
    }

    bool ParseCapacity(String^ text, int% value)
    {
        return text != nullptr && Int32::TryParse(
            text->Trim(), NumberStyles::None, CultureInfo::InvariantCulture, value);
    }
}

namespace MaxFlowApp
{
    MainForm::MainForm()
    {
        graph = new Graph();
        algorithm = new EdmondsKarp();
        lastStep = new FlowStep();

        BuildInterface();
        canvas->SetGraph(graph, algorithm, lastStep);
        RebuildMatrix();
        UpdateTerminals();
        ResetRun();
    }

    MainForm::~MainForm()
    {
        if (timer != nullptr)
        {
            timer->Stop();
            delete timer;
        }
        if (canvas != nullptr)
            canvas->SetGraph(nullptr, nullptr, nullptr);
        this->!MainForm();
    }

    MainForm::!MainForm()
    {
        delete lastStep;
        delete algorithm;
        delete graph;
        lastStep = nullptr;
        algorithm = nullptr;
        graph = nullptr;
    }

    void MainForm::BuildInterface()
    {
        SuspendLayout();
        Text = L"Максимальный поток в сети";
        Font = gcnew System::Drawing::Font(L"Segoe UI", 10);
        AutoScaleDimensions = SizeF(96, 96);
        AutoScaleMode = System::Windows::Forms::AutoScaleMode::Dpi;
        StartPosition = FormStartPosition::CenterScreen;
        ClientSize = System::Drawing::Size(1180, 796);
        MinimumSize = System::Drawing::Size(935, 705);
        BackColor = Background();
        ForeColor = Ink();

        TableLayoutPanel^ root = Stack();
        root->Padding = System::Windows::Forms::Padding(20, 15, 20, 16);
        root->RowCount = 4;
        root->RowStyles->Add(gcnew RowStyle(SizeType::Absolute, 120));
        root->RowStyles->Add(gcnew RowStyle(SizeType::Absolute, 74));
        root->RowStyles->Add(gcnew RowStyle(SizeType::Percent, 100));
        root->RowStyles->Add(gcnew RowStyle(SizeType::Absolute, 143));
        Controls->Add(root);

        TableLayoutPanel^ header = gcnew TableLayoutPanel();
        header->Dock = DockStyle::Fill;
        header->Margin = System::Windows::Forms::Padding(0, 0, 0, 10);
        header->Padding = System::Windows::Forms::Padding(12, 0, 12, 0);
        header->BackColor = Color::FromArgb(234, 240, 251);
        header->RowCount = 1;
        header->RowStyles->Add(gcnew RowStyle(SizeType::Percent, 100));
        header->ColumnCount = 3;
        header->ColumnStyles->Add(gcnew ColumnStyle(SizeType::Percent, 100));
        header->ColumnStyles->Add(gcnew ColumnStyle(SizeType::Absolute, 166));
        header->ColumnStyles->Add(gcnew ColumnStyle(SizeType::Absolute, 178));
        root->Controls->Add(header, 0, 0);

        TableLayoutPanel^ heading = Stack();
        heading->RowCount = 4;
        heading->RowStyles->Add(gcnew RowStyle(SizeType::Percent, 50));
        heading->RowStyles->Add(gcnew RowStyle(SizeType::Absolute, 43));
        heading->RowStyles->Add(gcnew RowStyle(SizeType::Absolute, 26));
        heading->RowStyles->Add(gcnew RowStyle(SizeType::Percent, 50));
        heading->Controls->Add(MakeLabel(L"Максимальный поток в сети", 22, Ink(), true), 0, 1);
        heading->Controls->Add(MakeLabel(L"Визуализация алгоритма Эдмондса — Карпа",
            10, Muted(), false), 0, 2);
        header->Controls->Add(heading, 0, 0);

        currentValue = MakeLabel(L"0", 16, Blue(), true);
        maximumValue = MakeLabel(L"—", 16, Ink(), true);
        AddMetric(header, 1, L"Текущий поток", currentValue);
        AddMetric(header, 2, L"Максимальный поток", maximumValue);

        FlowLayoutPanel^ toolbar = gcnew FlowLayoutPanel();
        toolbar->FlowDirection = FlowDirection::LeftToRight;
        toolbar->WrapContents = false;
        toolbar->Dock = DockStyle::Fill;
        toolbar->BackColor = Color::White;
        toolbar->Margin = System::Windows::Forms::Padding(0, 0, 0, 10);
        toolbar->Padding = System::Windows::Forms::Padding(12, 4, 12, 0);
        root->Controls->Add(toolbar, 0, 1);

        sourceBox = gcnew ComboBox();
        sinkBox = gcnew ComboBox();
        sourceBox->DropDownStyle = ComboBoxStyle::DropDownList;
        sinkBox->DropDownStyle = ComboBoxStyle::DropDownList;
        sourceBox->AccessibleName = L"Источник";
        sinkBox->AccessibleName = L"Сток";
        toolbar->Controls->Add(ToolbarField(L"Источник", sourceBox, 86));
        toolbar->Controls->Add(ToolbarField(L"Сток", sinkBox, 74));

        stepButton = MakeButton(L"Следующий шаг", 136, true);
        autoButton = MakeButton(L"Автоматический запуск", 180, false);
        resetButton = MakeButton(L"Сброс", 78, false);
        for each (Button^ button in gcnew array<Button^>{stepButton, autoButton, resetButton})
        {
            button->Margin = System::Windows::Forms::Padding(0, 20, 8, 0);
            toolbar->Controls->Add(button);
        }

        speed = gcnew TrackBar();
        speed->Minimum = 1;
        speed->Maximum = 10;
        speed->Value = 5;
        speed->TickStyle = TickStyle::None;
        speed->AutoSize = false;
        speed->AccessibleName = L"Скорость выполнения";
        toolbar->Controls->Add(ToolbarField(L"Скорость", speed, 123));

        TableLayoutPanel^ body = gcnew TableLayoutPanel();
        body->Dock = DockStyle::Fill;
        body->Margin = System::Windows::Forms::Padding(0);
        body->ColumnCount = 2;
        body->ColumnStyles->Add(gcnew ColumnStyle(SizeType::Percent, 62));
        body->ColumnStyles->Add(gcnew ColumnStyle(SizeType::Percent, 38));
        root->Controls->Add(body, 0, 2);

        TableLayoutPanel^ graphPane = Stack();
        graphPane->BackColor = Color::White;
        graphPane->Margin = System::Windows::Forms::Padding(0, 0, 10, 0);
        graphPane->Padding = System::Windows::Forms::Padding(12, 5, 12, 4);
        graphPane->RowCount = 3;
        graphPane->RowStyles->Add(gcnew RowStyle(SizeType::Absolute, 45));
        graphPane->RowStyles->Add(gcnew RowStyle(SizeType::Percent, 100));
        graphPane->RowStyles->Add(gcnew RowStyle(SizeType::Absolute, 43));
        body->Controls->Add(graphPane, 0, 0);

        TableLayoutPanel^ graphBar = gcnew TableLayoutPanel();
        graphBar->Dock = DockStyle::Fill;
        graphBar->Margin = System::Windows::Forms::Padding(0);
        graphBar->ColumnCount = 3;
        graphBar->ColumnStyles->Add(gcnew ColumnStyle(SizeType::Percent, 100));
        graphBar->ColumnStyles->Add(gcnew ColumnStyle(SizeType::Absolute, 84));
        graphBar->ColumnStyles->Add(gcnew ColumnStyle(SizeType::Absolute, 122));
        graphBar->Controls->Add(MakeLabel(L"Граф", 13, Ink(), true), 0, 0);
        exampleButton = MakeButton(L"Пример", 76, false);
        clearButton = MakeButton(L"Очистить граф", 122, false);
        clearButton->Margin = System::Windows::Forms::Padding(0);
        graphBar->Controls->Add(exampleButton, 1, 0);
        graphBar->Controls->Add(clearButton, 2, 0);
        graphPane->Controls->Add(graphBar, 0, 0);

        canvas = gcnew GraphCanvas();
        canvas->Dock = DockStyle::Fill;
        canvas->Margin = System::Windows::Forms::Padding(0);
        canvas->AccessibleName = L"Рабочая область графа";
        graphPane->Controls->Add(canvas, 0, 1);

        hint = MakeLabel(L"", 9, Muted(), false);
        graphPane->Controls->Add(hint, 0, 2);

        TableLayoutPanel^ matrixPane = Stack();
        matrixPane->BackColor = Color::White;
        matrixPane->Padding = System::Windows::Forms::Padding(12, 5, 12, 4);
        matrixPane->RowCount = 4;
        matrixPane->RowStyles->Add(gcnew RowStyle(SizeType::Absolute, 33));
        matrixPane->RowStyles->Add(gcnew RowStyle(SizeType::Absolute, 26));
        matrixPane->RowStyles->Add(gcnew RowStyle(SizeType::Percent, 100));
        matrixPane->RowStyles->Add(gcnew RowStyle(SizeType::Absolute, 43));
        body->Controls->Add(matrixPane, 1, 0);

        matrixPane->Controls->Add(MakeLabel(L"Матрица пропускных способностей", 12, Ink(), true), 0, 0);
        matrixPane->Controls->Add(MakeLabel(L"Строка → столбец. Ноль удаляет ребро.", 9, Muted(), false), 0, 1);

        matrix = gcnew DataGridView();
        matrix->Dock = DockStyle::Fill;
        matrix->Margin = System::Windows::Forms::Padding(0);
        matrix->AccessibleName = L"Матрица пропускных способностей";
        matrix->AllowUserToAddRows = false;
        matrix->AllowUserToDeleteRows = false;
        matrix->AllowUserToResizeRows = false;
        matrix->AllowUserToOrderColumns = false;
        matrix->MultiSelect = false;
        matrix->SelectionMode = DataGridViewSelectionMode::CellSelect;
        matrix->EditMode = DataGridViewEditMode::EditOnKeystrokeOrF2;
        matrix->ClipboardCopyMode = DataGridViewClipboardCopyMode::EnableWithoutHeaderText;
        matrix->BackgroundColor = Color::FromArgb(249, 251, 254);
        matrix->BorderStyle = BorderStyle::FixedSingle;
        matrix->GridColor = Border();
        matrix->EnableHeadersVisualStyles = false;
        matrix->ColumnHeadersDefaultCellStyle->BackColor = Background();
        matrix->RowHeadersDefaultCellStyle->BackColor = Background();
        matrix->ColumnHeadersDefaultCellStyle->ForeColor = Ink();
        matrix->RowHeadersDefaultCellStyle->ForeColor = Ink();
        matrix->ColumnHeadersDefaultCellStyle->Alignment = DataGridViewContentAlignment::MiddleCenter;
        matrix->RowHeadersDefaultCellStyle->Alignment = DataGridViewContentAlignment::MiddleCenter;
        matrix->RowHeadersWidth = 45;
        matrix->RowTemplate->Height = 29;
        matrix->DefaultCellStyle->Alignment = DataGridViewContentAlignment::MiddleCenter;
        matrix->DefaultCellStyle->SelectionBackColor = Color::FromArgb(224, 234, 255);
        matrix->DefaultCellStyle->SelectionForeColor = Ink();
        matrixPane->Controls->Add(matrix, 0, 2);

        vertexCount = MakeLabel(L"", 9, Muted(), true);
        matrixPane->Controls->Add(vertexCount, 0, 3);

        TableLayoutPanel^ logPane = Stack();
        logPane->BackColor = Color::White;
        logPane->Margin = System::Windows::Forms::Padding(0, 10, 0, 0);
        logPane->Padding = System::Windows::Forms::Padding(12, 3, 12, 10);
        logPane->RowCount = 2;
        logPane->RowStyles->Add(gcnew RowStyle(SizeType::Absolute, 31));
        logPane->RowStyles->Add(gcnew RowStyle(SizeType::Percent, 100));
        logPane->Controls->Add(MakeLabel(L"Журнал шагов", 12, Ink(), true), 0, 0);
        log = gcnew RichTextBox();
        log->Dock = DockStyle::Fill;
        log->Margin = System::Windows::Forms::Padding(0);
        log->ReadOnly = true;
        log->BackColor = Color::FromArgb(249, 251, 254);
        log->ForeColor = Ink();
        log->BorderStyle = BorderStyle::FixedSingle;
        log->DetectUrls = false;
        log->AccessibleName = L"Журнал шагов";
        logPane->Controls->Add(log, 0, 1);
        root->Controls->Add(logPane, 0, 3);

        timer = gcnew Timer();
        canvas->MouseClick += gcnew MouseEventHandler(this, &MainForm::CanvasClick);
        matrix->CellValidating += gcnew DataGridViewCellValidatingEventHandler(this, &MainForm::ValidateCell);
        matrix->CellEndEdit += gcnew DataGridViewCellEventHandler(this, &MainForm::FinishCellEdit);
        sourceBox->SelectedIndexChanged += gcnew EventHandler(this, &MainForm::TerminalChanged);
        sinkBox->SelectedIndexChanged += gcnew EventHandler(this, &MainForm::TerminalChanged);
        stepButton->Click += gcnew EventHandler(this, &MainForm::StepClick);
        autoButton->Click += gcnew EventHandler(this, &MainForm::AutoClick);
        resetButton->Click += gcnew EventHandler(this, &MainForm::ResetClick);
        exampleButton->Click += gcnew EventHandler(this, &MainForm::ExampleClick);
        clearButton->Click += gcnew EventHandler(this, &MainForm::ClearClick);
        speed->ValueChanged += gcnew EventHandler(this, &MainForm::SpeedChanged);
        timer->Tick += gcnew EventHandler(this, &MainForm::TimerTick);
        SpeedChanged(nullptr, EventArgs::Empty);
        ResumeLayout(true);
    }

    void MainForm::RebuildMatrix()
    {
        matrix->SuspendLayout();
        matrix->Rows->Clear();
        matrix->Columns->Clear();
        int count = graph->VertexCount();

        for (int to = 0; to < count; ++to)
        {
            DataGridViewTextBoxColumn^ column = gcnew DataGridViewTextBoxColumn();
            column->HeaderText = (to + 1).ToString();
            column->SortMode = DataGridViewColumnSortMode::NotSortable;
            column->MinimumWidth = 54;
            column->AutoSizeMode = DataGridViewAutoSizeColumnMode::AllCells;
            column->MaxInputLength = 32;
            matrix->Columns->Add(column);
        }

        for (int from = 0; from < count; ++from)
        {
            DataGridViewRow^ row = matrix->Rows[matrix->Rows->Add()];
            row->HeaderCell->Value = (from + 1).ToString();
            for (int to = 0; to < count; ++to)
                row->Cells[to]->Value = graph->Capacity(from, to).ToString();

            row->Cells[from]->ReadOnly = true;
            row->Cells[from]->Style->BackColor = Background();
            row->Cells[from]->Style->ForeColor = Muted();
        }
        matrix->ClearSelection();
        matrix->ResumeLayout();
        vertexCount->Text = String::Format(L"Вершины   {0} / {1}", count, Graph::MaxVertices);
    }

    void MainForm::UpdateTerminals()
    {
        // При добавлении вершины сохраняем сделанный вручную выбор.
        int previousSource = sourceBox->SelectedIndex;
        int previousSink = sinkBox->SelectedIndex;
        int count = graph->VertexCount();
        updatingTerminals = true;
        sourceBox->Items->Clear();
        sinkBox->Items->Clear();
        for (int i = 0; i < count; ++i)
        {
            sourceBox->Items->Add((i + 1).ToString());
            sinkBox->Items->Add((i + 1).ToString());
        }
        if (count > 0)
        {
            sourceBox->SelectedIndex = previousSource >= 0 && previousSource < count ? previousSource : 0;
            sinkBox->SelectedIndex = sinkChosen && previousSink >= 0 && previousSink < count
                ? previousSink : count - 1;
        }
        updatingTerminals = false;
        TerminalChanged(nullptr, EventArgs::Empty);
    }

    void MainForm::UpdateControls()
    {
        bool hasVertices = graph->VertexCount() > 0;
        bool canRun = graph->VertexCount() >= 2 && (!runStarted || !algorithm->IsFinished());
        stepButton->Enabled = canRun && !timer->Enabled;
        stepButton->BackColor = stepButton->Enabled ? Blue() : Color::FromArgb(231, 237, 247);
        stepButton->FlatAppearance->BorderColor = stepButton->Enabled ? Blue() : Border();
        autoButton->Enabled = canRun;
        autoButton->Text = timer->Enabled ? L"Пауза" : L"Автоматический запуск";
        resetButton->Enabled = runStarted;
        sourceBox->Enabled = hasVertices && !runStarted;
        sinkBox->Enabled = hasVertices && !runStarted;
        matrix->ReadOnly = runStarted;
        exampleButton->Enabled = !runStarted;
        clearButton->Enabled = hasVertices && !runStarted;

        if (runStarted)
            hint->Text = L"Синий — увеличивающий путь. Пунктир — отмена потока.";
        else if (canvas->SelectedVertex >= 0)
            hint->Text = String::Format(L"Вершина {0} выбрана. Щёлкните конечную вершину ребра.",
                canvas->SelectedVertex + 1);
        else
            hint->Text = L"Щёлкните по полю, чтобы добавить вершину. Для ребра выберите две вершины по порядку.";
    }

    void MainForm::AddMessage(String^ message)
    {
        log->AppendText(message + Environment::NewLine);
        log->SelectionStart = log->TextLength;
        log->ScrollToCaret();
    }

    void MainForm::ResetRun()
    {
        timer->Stop();
        algorithm->Reset();
        *lastStep = FlowStep{};
        runStarted = false;
        stepNumber = 0;
        canvas->SelectedVertex = -1;
        currentValue->Text = L"0";
        maximumValue->Text = L"—";
        log->Clear();
        UpdateControls();
        canvas->Invalidate();
    }

    bool MainForm::BeginRun()
    {
        bool ready = false;
        if (runStarted)
        {
            ready = !algorithm->IsFinished();
        }
        else if (CommitMatrix())
        {
            int source = sourceBox->SelectedIndex;
            int sink = sinkBox->SelectedIndex;
            ready = algorithm->Start(*graph, source, sink);
            if (ready)
            {
                runStarted = true;
                canvas->SelectedVertex = -1;
                log->Clear();
                AddMessage(String::Format(L"Начальная остаточная сеть. Источник {0}, сток {1}.",
                    source + 1, sink + 1));
                UpdateControls();
            }
            else
            {
                AddMessage(L"Выберите разные вершины для источника и стока.");
            }
        }

        return ready;
    }

    void MainForm::Advance()
    {
        FlowStep step{};
        if (algorithm->NextStep(step))
        {
            *lastStep = step;
            ++stepNumber;
            currentValue->Text = algorithm->TotalFlow().ToString();
            array<String^>^ path = gcnew array<String^>(step.length);
            for (int i = 0; i < step.length; ++i)
                path[i] = (step.vertices[i] + 1).ToString();
            AddMessage(String::Format(
                L"Шаг {0}. Найден увеличивающий путь {1} с остаточной пропускной способностью {2}. Поток увеличен.",
                stepNumber, String::Join(L" → ", path), step.added));

            for (int i = 0; i + 1 < step.length; ++i)
            {
                if (step.canceled[i] > 0)
                    AddMessage(String::Format(L"Отменено {0} ед. потока на исходном ребре {1} → {2}.",
                        step.canceled[i], step.vertices[i + 1] + 1, step.vertices[i] + 1));
            }
        }
        else
        {
            timer->Stop();
            maximumValue->Text = algorithm->TotalFlow().ToString();
            AddMessage(String::Format(L"Увеличивающих путей больше нет. Максимальный поток равен {0}.",
                algorithm->TotalFlow()));
            UpdateControls();
        }
        canvas->Invalidate();
    }

    bool MainForm::AskCapacity(int from, int to, int% value)
    {
        Form^ dialog = gcnew Form();
        dialog->Text = String::Format(L"Ребро {0} → {1}", from + 1, to + 1);
        dialog->Font = Font;
        dialog->ClientSize = System::Drawing::Size(366, 149);
        dialog->StartPosition = FormStartPosition::CenterParent;
        dialog->FormBorderStyle = System::Windows::Forms::FormBorderStyle::FixedDialog;
        dialog->MaximizeBox = false;
        dialog->MinimizeBox = false;
        dialog->ShowInTaskbar = false;
        dialog->BackColor = Background();

        Label^ caption = MakeLabel(L"Пропускная способность (0 удаляет ребро)", 10, Ink(), false);
        caption->Dock = DockStyle::None;
        caption->SetBounds(14, 11, 338, 23);
        dialog->Controls->Add(caption);

        TextBox^ input = gcnew TextBox();
        input->Text = value.ToString();
        input->MaxLength = 32;
        input->AccessibleName = L"Пропускная способность ребра";
        input->SetBounds(14, 39, 338, 25);
        dialog->Controls->Add(input);

        Label^ error = MakeLabel(L"", 9, Color::Firebrick, false);
        error->Dock = DockStyle::None;
        error->SetBounds(14, 66, 338, 26);
        dialog->Controls->Add(error);

        Button^ save = MakeButton(L"Сохранить", 104, true);
        Button^ cancel = MakeButton(L"Отмена", 92, false);
        save->Location = Point(147, 101);
        cancel->Location = Point(260, 101);
        save->DialogResult = System::Windows::Forms::DialogResult::OK;
        cancel->DialogResult = System::Windows::Forms::DialogResult::Cancel;
        dialog->Controls->Add(save);
        dialog->Controls->Add(cancel);
        dialog->AcceptButton = save;
        dialog->CancelButton = cancel;
        dialog->ActiveControl = input;

        bool accepted = false;
        bool retry;
        do
        {
            input->SelectAll();
            retry = false;
            if (dialog->ShowDialog(this) == System::Windows::Forms::DialogResult::OK)
            {
                accepted = ParseCapacity(input->Text, value);
                retry = !accepted;
                if (retry)
                {
                    error->Text = L"Введите целое число от 0 до 2 147 483 647.";
                    dialog->ActiveControl = input;
                }
            }
        } while (retry);
        delete dialog;
        return accepted;
    }

    void MainForm::CanvasClick(Object^, MouseEventArgs^ args)
    {
        if (args->Button == System::Windows::Forms::MouseButtons::Left && !runStarted && CommitMatrix())
        {
            int vertex = canvas->HitVertex(args->Location);
            int previousVertex = canvas->SelectedVertex;
            if (vertex < 0 && previousVertex < 0)
            {
                if (graph->VertexCount() >= Graph::MaxVertices)
                    AddMessage(L"Достигнут предел: 20 вершин.");
                else if (!canvas->CanPlaceVertex(args->Location))
                    AddMessage(L"Выберите место чуть дальше от края или другой вершины.");
                else if (graph->AddVertex())
                {
                    canvas->AddVertexPosition(args->Location);
                    RebuildMatrix();
                    UpdateTerminals();
                }
            }
            else if (vertex >= 0 && previousVertex < 0)
            {
                canvas->SelectedVertex = vertex;
            }
            else
            {
                canvas->SelectedVertex = -1;
                if (vertex >= 0 && vertex != previousVertex)
                {
                    int capacity = graph->Capacity(previousVertex, vertex);
                    if (AskCapacity(previousVertex, vertex, capacity))
                    {
                        graph->SetCapacity(previousVertex, vertex, capacity);
                        matrix->Rows[previousVertex]->Cells[vertex]->Value = capacity.ToString();
                    }
                }
            }

            UpdateControls();
            canvas->Invalidate();
        }
    }

    void MainForm::TerminalChanged(Object^ sender, EventArgs^)
    {
        if (!updatingTerminals)
        {
            if (sender == sinkBox)
                sinkChosen = true;
            canvas->Source = sourceBox->SelectedIndex;
            canvas->Sink = sinkBox->SelectedIndex;
            canvas->Invalidate();
            UpdateControls();
        }
    }

    bool MainForm::CommitMatrix()
    {
        // При запуске и работе мышью проверяем также ещё не подтверждённый текст ячейки.
        bool valid = !matrix->IsCurrentCellInEditMode ||
            CheckMatrixInput(matrix->CurrentCell, matrix->EditingControl->Text);
        return valid && matrix->EndEdit();
    }

    bool MainForm::CheckMatrixInput(DataGridViewCell^ cell, String^ text)
    {
        int capacity;
        bool valid = ParseCapacity(text, capacity);
        if (!valid)
        {
            String^ message = L"Введите целое число от 0 до 2 147 483 647. Esc отменяет ввод.";
            if (cell->ErrorText != message)
                AddMessage(message);
            cell->ErrorText = message;
            hint->Text = message;
        }
        return valid;
    }

    void MainForm::ValidateCell(Object^, DataGridViewCellValidatingEventArgs^ args)
    {
        int row = args->RowIndex;
        int column = args->ColumnIndex;
        if (row >= 0 && column >= 0 && row != column && matrix->IsCurrentCellInEditMode)
        {
            args->Cancel = !CheckMatrixInput(matrix->Rows[row]->Cells[column],
                Convert::ToString(args->FormattedValue));
        }
    }

    void MainForm::FinishCellEdit(Object^, DataGridViewCellEventArgs^ args)
    {
        int row = args->RowIndex;
        int column = args->ColumnIndex;
        if (row >= 0 && column >= 0 && row != column)
        {
            DataGridViewCell^ cell = matrix->Rows[row]->Cells[column];
            cell->ErrorText = L"";
            int capacity;
            if (ParseCapacity(Convert::ToString(cell->Value), capacity))
                graph->SetCapacity(row, column, capacity);
            cell->Value = graph->Capacity(row, column).ToString();
            canvas->Invalidate();
            UpdateControls();
        }
    }

    void MainForm::StepClick(Object^, EventArgs^)
    {
        if (BeginRun())
            Advance();
    }

    void MainForm::AutoClick(Object^, EventArgs^)
    {
        if (timer->Enabled)
        {
            timer->Stop();
            UpdateControls();
        }
        else if (BeginRun())
        {
            timer->Start();
            UpdateControls();
            Advance();
        }
    }

    void MainForm::ResetClick(Object^, EventArgs^)
    {
        ResetRun();
    }

    void MainForm::ExampleClick(Object^, EventArgs^)
    {
        if (CommitMatrix())
        {
            graph->Clear();
            canvas->ClearPositions();
            sinkChosen = false;
            sourceBox->SelectedIndex = -1;
            for (int i = 0; i < 6; ++i)
                graph->AddVertex();
            canvas->SetVertexPosition(0, PointF(0.10f, 0.49f));
            canvas->SetVertexPosition(1, PointF(0.33f, 0.20f));
            canvas->SetVertexPosition(2, PointF(0.33f, 0.80f));
            canvas->SetVertexPosition(3, PointF(0.65f, 0.20f));
            canvas->SetVertexPosition(4, PointF(0.65f, 0.80f));
            canvas->SetVertexPosition(5, PointF(0.90f, 0.49f));

            // На втором шаге обратный переход 4 → 2 снимет поток с ребра 2 → 4.
            graph->SetCapacity(0, 1, 1);
            graph->SetCapacity(0, 2, 1);
            graph->SetCapacity(1, 3, 1);
            graph->SetCapacity(1, 4, 1);
            graph->SetCapacity(2, 3, 1);
            graph->SetCapacity(3, 5, 1);
            graph->SetCapacity(4, 5, 1);

            RebuildMatrix();
            UpdateTerminals();
            ResetRun();
            AddMessage(L"Загружен пример. На втором шаге можно увидеть обратный переход в остаточной сети.");
        }
    }

    void MainForm::ClearClick(Object^, EventArgs^)
    {
        if (CommitMatrix())
        {
            graph->Clear();
            canvas->ClearPositions();
            sinkChosen = false;
            RebuildMatrix();
            UpdateTerminals();
            ResetRun();
        }
    }

    void MainForm::SpeedChanged(Object^, EventArgs^)
    {
        timer->Interval = 2100 - speed->Value * 190;
    }

    void MainForm::TimerTick(Object^, EventArgs^)
    {
        Advance();
    }
}
