#pragma once

#include "Graph.h"
#include "EdmondsKarp.h"

using namespace System::Drawing;
using namespace System::Windows::Forms;

namespace MaxFlowApp
{
    public ref class GraphCanvas : public Panel
    {
    public:
        GraphCanvas();

        property int Source;
        property int Sink;
        property int SelectedVertex;

        int HitVertex(Point location);
        bool CanPlaceVertex(Point location);
        void AddVertexPosition(Point location);
        void ClearPositions();
        void SetVertexPosition(int vertex, PointF relativePosition);

    internal:
        void SetGraph(const Graph* newGraph, const EdmondsKarp* newAlgorithm, const FlowStep* newStep);

    protected:
        virtual void OnPaint(PaintEventArgs^ eventArgs) override;

    private:
        literal int VertexRadius = 19;
        literal int MarginSize = 36;

        const Graph* graph;
        const EdmondsKarp* algorithm;
        const FlowStep* lastStep;
        array<PointF>^ positions;
        int positionCount;

        PointF RelativePosition(Point location);
        PointF CanvasPosition(PointF relativePosition);
        bool EdgePoints(int from, int to, float offset, PointF% start, PointF% end);
        void DrawArrow(Graphics^ painter, PointF start, PointF end, Color color);
        void DrawEdge(Graphics^ painter, int from, int to, bool highlighted);
        void DrawReverseEdge(Graphics^ painter, int from, int to);
        void DrawEdgeLabel(Graphics^ painter, System::Drawing::Font^ font, int from, int to,
            System::Collections::Generic::List<RectangleF>^ labels);
        void DrawVertex(Graphics^ painter, System::Drawing::Font^ font, int vertex);
    };
}
