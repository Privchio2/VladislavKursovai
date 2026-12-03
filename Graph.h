#pragma once

class Graph
{
public:
    static constexpr int MaxVertices = 20;

    int VertexCount() const;
    bool AddVertex();
    void Clear();
    bool SetCapacity(int from, int to, int capacity);
    int Capacity(int from, int to) const;

private:
    bool HasVertex(int vertex) const;

    int vertexCount = 0;
    int capacityMatrix[MaxVertices][MaxVertices] = {};
};
