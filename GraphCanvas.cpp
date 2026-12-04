#include "GraphCanvas.h"

using namespace System;
using namespace System::Collections::Generic;
using namespace System::Drawing::Drawing2D;

namespace MaxFlowApp
{
    GraphCanvas::GraphCanvas()
    {
        graph = nullptr;
        algorithm = nullptr;
        lastStep = nullptr;
        positions = gcnew array<PointF>(Graph::MaxVertices);
        positionCount = 0;
        Source = -1;
        Sink = -1;
        SelectedVertex = -1;
        BackColor = Color::White;
        DoubleBuffered = true;
        SetStyle(ControlStyles::ResizeRedraw, true);
    }

    void GraphCanvas::SetGraph(const Graph* newGraph, const EdmondsKarp* newAlgorithm, const FlowStep* newStep)
    {
        graph = newGraph;
        algorithm = newAlgorithm;
        lastStep = newStep;
        Invalidate();
    }

    PointF GraphCanvas::RelativePosition(Point location)
    {
        float width = static_cast<float>(Math::Max(1, ClientSize.Width - 2 * MarginSize));
        float height = static_cast<float>(Math::Max(1, ClientSize.Height - 2 * MarginSize));
        return PointF(
            Math::Min(1.0f, Math::Max(0.0f, (location.X - MarginSize) / width)),
            Math::Min(1.0f, Math::Max(0.0f, (location.Y - MarginSize) / height)));
    }

    PointF GraphCanvas::CanvasPosition(PointF relativePosition)
    {
        return PointF(
            MarginSize + relativePosition.X * Math::Max(1, ClientSize.Width - 2 * MarginSize),
            MarginSize + relativePosition.Y * Math::Max(1, ClientSize.Height - 2 * MarginSize));
    }

    int GraphCanvas::HitVertex(Point location)
    {
        int hit = -1;
        for (int vertex = positionCount - 1; vertex >= 0 && hit == -1; --vertex)
        {
            PointF center = CanvasPosition(positions[vertex]);
            float dx = center.X - location.X;
            float dy = center.Y - location.Y;
            if (dx * dx + dy * dy <= VertexRadius * VertexRadius)
                hit = vertex;
        }
        return hit;
    }

    bool GraphCanvas::CanPlaceVertex(Point location)
    {
        PointF candidate = CanvasPosition(RelativePosition(location));
        const int minimumDistance = 2 * VertexRadius + 14;
        bool canPlace = true;
        for (int vertex = 0; vertex < positionCount && canPlace; ++vertex)
        {
            PointF center = CanvasPosition(positions[vertex]);
            float dx = center.X - candidate.X;
            float dy = center.Y - candidate.Y;
            canPlace = dx * dx + dy * dy >= minimumDistance * minimumDistance;
        }
        return canPlace;
    }

    void GraphCanvas::AddVertexPosition(Point location)
    {
        SetVertexPosition(positionCount, RelativePosition(location));
    }

    void GraphCanvas::ClearPositions()
    {
        positionCount = 0;
        SelectedVertex = -1;
        Invalidate();
    }

    void GraphCanvas::SetVertexPosition(int vertex, PointF relativePosition)
    {
        if (vertex >= 0 && vertex < Graph::MaxVertices)
        {
            // Координаты хранятся в долях ширины и высоты, чтобы граф масштабировался вместе с окном.
            positions[vertex] = relativePosition;
            positionCount = Math::Max(positionCount, vertex + 1);
            Invalidate();
        }
    }

    bool GraphCanvas::EdgePoints(int from, int to, float offset, PointF% start, PointF% end)
    {
        PointF first = CanvasPosition(positions[from]);
        PointF second = CanvasPosition(positions[to]);
        float dx = second.X - first.X;
        float dy = second.Y - first.Y;
        float length = static_cast<float>(Math::Sqrt(dx * dx + dy * dy));
        float trim = static_cast<float>(Math::Sqrt(VertexRadius * VertexRadius - offset * offset));
        bool hasSpace = length > 2 * trim;
        if (hasSpace)
        {
            float x = dx / length;
            float y = dy / length;
            // Сдвиг вдоль нормали разводит рёбра между одной парой вершин.
            start = PointF(first.X + x * trim - y * offset, first.Y + y * trim + x * offset);
            end = PointF(second.X - x * trim - y * offset, second.Y - y * trim + x * offset);
        }
        return hasSpace;
    }

    void GraphCanvas::DrawArrow(Graphics^ painter, PointF start, PointF end, Color color)
    {
        float dx = end.X - start.X;
        float dy = end.Y - start.Y;
        float length = static_cast<float>(Math::Sqrt(dx * dx + dy * dy));
        float arrowLength = Math::Min(10.0f, length);
        float x = dx / length;
        float y = dy / length;
        PointF basePoint(end.X - x * arrowLength, end.Y - y * arrowLength);
        array<PointF>^ triangle = gcnew array<PointF>
        {
            end,
            PointF(basePoint.X - y * 4.5f, basePoint.Y + x * 4.5f),
            PointF(basePoint.X + y * 4.5f, basePoint.Y - x * 4.5f)
        };
        SolidBrush^ brush = gcnew SolidBrush(color);
        painter->FillPolygon(brush, triangle);
        delete brush;
    }

    void GraphCanvas::DrawEdge(Graphics^ painter, int from, int to, bool highlighted)
    {
        float offset = graph->Capacity(to, from) > 0 ? 8.0f : 0.0f;
        PointF start, end;
        if (EdgePoints(from, to, offset, start, end))
        {
            Color blue = Color::FromArgb(40, 88, 203);
            Color teal = Color::FromArgb(18, 128, 120);
            Color lineColor = Color::FromArgb(143, 157, 177);
            if (highlighted)
            {
                Pen^ highlight = gcnew Pen(Color::FromArgb(76, blue), 10.0f);
                painter->DrawLine(highlight, start, end);
                delete highlight;
                lineColor = blue;
            }

            Pen^ edgePen = gcnew Pen(lineColor, 2.0f);
            painter->DrawLine(edgePen, start, end);
            delete edgePen;

            int capacity = graph->Capacity(from, to);
            int flow = algorithm == nullptr ? 0 : algorithm->EdgeFlow(from, to);
            if (flow > 0)
            {
                // Доля длины цветной части соответствует отношению потока к ёмкости.
                float fraction = static_cast<float>(static_cast<double>(flow) / capacity);
                PointF filledTo(start.X + (end.X - start.X) * fraction,
                    start.Y + (end.Y - start.Y) * fraction);
                Pen^ flowPen = gcnew Pen(teal, 4.0f);
                painter->DrawLine(flowPen, start, filledTo);
                delete flowPen;
            }

            DrawArrow(painter, start, end, flow == capacity && !highlighted ? teal : lineColor);
        }
    }

    void GraphCanvas::DrawReverseEdge(Graphics^ painter, int from, int to)
    {
        float offset = graph->Capacity(from, to) > 0 ? 14.0f : 6.0f;
        PointF start, end;
        if (EdgePoints(to, from, offset, start, end))
        {
            // Остаточный переход идёт в направлении, обратном исходному ребру.
            Color amber = Color::FromArgb(174, 89, 15);
            Pen^ reversePen = gcnew Pen(amber, 3.0f);
            reversePen->DashStyle = DashStyle::Dash;
            painter->DrawLine(reversePen, end, start);
            delete reversePen;
            DrawArrow(painter, end, start, amber);
        }
    }

    void GraphCanvas::DrawEdgeLabel(Graphics^ painter, Drawing::Font^ font, int from, int to,
        List<RectangleF>^ labels)
    {
        float offset = graph->Capacity(to, from) > 0 ? 8.0f : 0.0f;
        PointF start, end;
        if (EdgePoints(from, to, offset, start, end))
        {
            int flow = algorithm == nullptr ? 0 : algorithm->EdgeFlow(from, to);
            String^ text = String::Format(L"{0} / {1}", flow, graph->Capacity(from, to));
            SizeF textSize = painter->MeasureString(text, font);

            float dx = end.X - start.X;
            float dy = end.Y - start.Y;
            float length = static_cast<float>(Math::Sqrt(dx * dx + dy * dy));
            float normalX = -dy / length;
            float normalY = dx / length;
            float labelOffset = (Math::Abs(normalX) * textSize.Width + Math::Abs(normalY) * textSize.Height) / 2 + 3.0f;
            RectangleF bounds;
            const float anchors[] = { 0.50f, 0.35f, 0.65f };
            bool positionFound = false;
            // При пересечении подписей пробуем сдвинуть новую подпись вдоль ребра.
            for (int i = 0; i < 3 && !positionFound; ++i)
            {
                float x = start.X + dx * anchors[i] + normalX * labelOffset;
                float y = start.Y + dy * anchors[i] + normalY * labelOffset;
                float left = Math::Max(1.0f, Math::Min(x - textSize.Width / 2, ClientSize.Width - textSize.Width - 1));
                float top = Math::Max(1.0f, Math::Min(y - textSize.Height / 2, ClientSize.Height - textSize.Height - 1));
                RectangleF candidate(left, top, textSize.Width, textSize.Height);
                if (i == 0)
                    bounds = candidate;

                bool intersects = false;
                for (int j = 0; j < labels->Count && !intersects; ++j)
                    intersects = candidate.IntersectsWith(labels[j]);
                if (!intersects)
                {
                    bounds = candidate;
                    positionFound = true;
                }
            }

            labels->Add(bounds);
            SolidBrush^ background = gcnew SolidBrush(Color::FromArgb(245, Color::White));
            SolidBrush^ foreground = gcnew SolidBrush(Color::FromArgb(43, 61, 87));
            painter->FillRectangle(background, bounds);
            painter->DrawString(text, font, foreground, bounds.Location);
            delete foreground;
            delete background;
        }
    }

    void GraphCanvas::DrawVertex(Graphics^ painter, Drawing::Font^ font, int vertex)
    {
        PointF center = CanvasPosition(positions[vertex]);
        RectangleF circle(center.X - VertexRadius, center.Y - VertexRadius,
            2 * VertexRadius, 2 * VertexRadius);
        Color ring = Color::FromArgb(126, 145, 169);
        Color fill = Color::White;
        if (vertex == Sink)
        {
            ring = Color::FromArgb(18, 128, 120);
            fill = Color::FromArgb(232, 249, 246);
        }
        if (vertex == Source)
        {
            ring = Color::FromArgb(40, 88, 203);
            fill = Color::FromArgb(234, 241, 255);
        }
        if (vertex == SelectedVertex)
        {
            RectangleF selection = circle;
            selection.Inflate(4.0f, 4.0f);
            Pen^ selectionPen = gcnew Pen(Color::FromArgb(40, 88, 203), 2.0f);
            selectionPen->DashStyle = DashStyle::Dash;
            painter->DrawEllipse(selectionPen, selection);
            delete selectionPen;
        }

        SolidBrush^ fillBrush = gcnew SolidBrush(fill);
        Pen^ ringPen = gcnew Pen(ring, 2.0f);
        painter->FillEllipse(fillBrush, circle);
        painter->DrawEllipse(ringPen, circle);
        String^ number = Convert::ToString(vertex + 1);
        SizeF size = painter->MeasureString(number, font);
        SolidBrush^ textBrush = gcnew SolidBrush(Color::FromArgb(28, 44, 69));
        painter->DrawString(number, font, textBrush, center.X - size.Width / 2, center.Y - size.Height / 2);
        delete textBrush;
        delete ringPen;
        delete fillBrush;
    }

    void GraphCanvas::OnPaint(PaintEventArgs^ eventArgs)
    {
        Panel::OnPaint(eventArgs);
        Graphics^ painter = eventArgs->Graphics;
        painter->SmoothingMode = SmoothingMode::AntiAlias;

        SolidBrush^ dotBrush = gcnew SolidBrush(Color::FromArgb(225, 233, 244));
        for (int y = 16; y < ClientSize.Height; y += 24)
            for (int x = 16; x < ClientSize.Width; x += 24)
                painter->FillEllipse(dotBrush, x, y, 2, 2);
        delete dotBrush;

        int vertexCount = graph == nullptr ? 0 : Math::Min(graph->VertexCount(), positionCount);
        if (vertexCount > 0)
        {
            for (int from = 0; from < vertexCount; ++from)
                for (int to = 0; to < vertexCount; ++to)
                    if (graph->Capacity(from, to) > 0)
                        DrawEdge(painter, from, to, false);

            // Выбранный путь рисуется поверх обычных рёбер, чтобы оставаться заметным на пересечениях.
            if (lastStep != nullptr)
            {
                for (int i = 0; i + 1 < lastStep->length; ++i)
                {
                    int from = lastStep->vertices[i];
                    int to = lastStep->vertices[i + 1];
                    if (from < vertexCount && to < vertexCount)
                    {
                        if (lastStep->added > lastStep->canceled[i])
                            DrawEdge(painter, from, to, true);
                        if (lastStep->canceled[i] > 0)
                            DrawReverseEdge(painter, from, to);
                    }
                }
            }

            Drawing::Font^ edgeFont = gcnew Drawing::Font(L"Segoe UI", 9.0f);
            Drawing::Font^ vertexFont = gcnew Drawing::Font(L"Segoe UI", 11.0f, FontStyle::Bold);
            List<RectangleF>^ labels = gcnew List<RectangleF>();
            for (int from = 0; from < vertexCount; ++from)
                for (int to = 0; to < vertexCount; ++to)
                    if (graph->Capacity(from, to) > 0)
                        DrawEdgeLabel(painter, edgeFont, from, to, labels);

            for (int vertex = 0; vertex < vertexCount; ++vertex)
                DrawVertex(painter, vertexFont, vertex);
            delete vertexFont;
            delete edgeFont;
        }
    }
}
