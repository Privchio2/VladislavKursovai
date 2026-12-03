#pragma once

#include "GraphCanvas.h"
#include "Graph.h"
#include "EdmondsKarp.h"

using namespace System;
using namespace System::Drawing;
using namespace System::Windows::Forms;

namespace MaxFlowApp
{
    public ref class MainForm : public Form
    {
    public:
        MainForm();

    protected:
        ~MainForm();
        !MainForm();

    private:
        Graph* graph;
        EdmondsKarp* algorithm;
        FlowStep* lastStep;

        GraphCanvas^ canvas;
        DataGridView^ matrix;
        ComboBox^ sourceBox;
        ComboBox^ sinkBox;
        Button^ stepButton;
        Button^ autoButton;
        Button^ resetButton;
        Button^ exampleButton;
        Button^ clearButton;
        TrackBar^ speed;
        RichTextBox^ log;
        Label^ hint;
        Label^ vertexCount;
        Label^ currentValue;
        Label^ maximumValue;
        Timer^ timer;

        bool runStarted;
        bool updatingTerminals;
        bool sinkChosen;
        int stepNumber;

        void BuildInterface();
        void RebuildMatrix();
        void UpdateTerminals();
        void UpdateControls();
        void AddMessage(String^ message);
        void ResetRun();
        void Advance();
        bool BeginRun();
        bool AskCapacity(int from, int to, int% value);
        bool CommitMatrix();
        bool CheckMatrixInput(DataGridViewCell^ cell, String^ text);

        void CanvasClick(Object^ sender, MouseEventArgs^ args);
        void TerminalChanged(Object^ sender, EventArgs^ args);
        void ValidateCell(Object^ sender, DataGridViewCellValidatingEventArgs^ args);
        void FinishCellEdit(Object^ sender, DataGridViewCellEventArgs^ args);
        void StepClick(Object^ sender, EventArgs^ args);
        void AutoClick(Object^ sender, EventArgs^ args);
        void ResetClick(Object^ sender, EventArgs^ args);
        void ExampleClick(Object^ sender, EventArgs^ args);
        void ClearClick(Object^ sender, EventArgs^ args);
        void SpeedChanged(Object^ sender, EventArgs^ args);
        void TimerTick(Object^ sender, EventArgs^ args);
    };
}
