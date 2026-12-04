#include "EdmondsKarp.h"

#include <algorithm>
#include <climits>
#include <queue>

bool EdmondsKarp::Start(const Graph& graph, int sourceVertex, int sinkVertex)
{
    Reset();

    int count = graph.VertexCount();
    bool valid = sourceVertex >= 0 && sourceVertex < count &&
        sinkVertex >= 0 && sinkVertex < count && sourceVertex != sinkVertex;
    if (valid)
    {
        vertexCount = count;
        source = sourceVertex;
        sink = sinkVertex;
        finished = false;

        // До первого шага поток равен нулю, поэтому остаток равен исходной ёмкости.
        for (int from = 0; from < vertexCount; ++from)
            for (int to = 0; to < vertexCount; ++to)
                residual[from][to] = graph.Capacity(from, to);
    }

    return valid;
}

void EdmondsKarp::Reset()
{
    for (int from = 0; from < vertexCount; ++from)
    {
        for (int to = 0; to < vertexCount; ++to)
        {
            residual[from][to] = 0;
            flow[from][to] = 0;
        }
    }

    vertexCount = 0;
    finished = true;
    totalFlow = 0;
}

bool EdmondsKarp::NextStep(FlowStep& step)
{
    step = FlowStep{};
    int parent[Graph::MaxVertices];
    bool pathFound = !finished && FindPath(parent);
    if (pathFound)
    {
        // Идём от стока к источнику по предкам и одновременно ищем узкое место.
        step.added = LLONG_MAX;
        for (int vertex = sink; vertex != source; vertex = parent[vertex])
        {
            step.vertices[step.length++] = vertex;
            step.added = (std::min)(step.added, residual[parent[vertex]][vertex]);
        }
        step.vertices[step.length++] = source;
        std::reverse(step.vertices, step.vertices + step.length);

        for (int i = 0; i + 1 < step.length; ++i)
        {
            int from = step.vertices[i];
            int to = step.vertices[i + 1];

            // Сначала возвращаем встречный поток. Если в графе есть ребро вперёд,
            // остаток увеличения может пройти по нему.
            int returned = static_cast<int>((std::min)(step.added, static_cast<long long>(flow[to][from])));
            step.canceled[i] = returned;
            flow[to][from] -= returned;
            flow[from][to] += static_cast<int>(step.added - returned);

            residual[from][to] -= step.added;
            residual[to][from] += step.added;
        }

        totalFlow += step.added;
    }
    else
    {
        finished = true;
    }

    return pathFound;
}

bool EdmondsKarp::IsFinished() const
{
    return finished;
}

long long EdmondsKarp::TotalFlow() const
{
    return totalFlow;
}

int EdmondsKarp::EdgeFlow(int from, int to) const
{
    bool valid = from >= 0 && from < vertexCount && to >= 0 && to < vertexCount;
    return valid ? flow[from][to] : 0;
}

bool EdmondsKarp::FindPath(int parent[]) const
{
    for (int vertex = 0; vertex < vertexCount; ++vertex)
        parent[vertex] = -1;

    std::queue<int> vertices;
    parent[source] = source;
    vertices.push(source);

    // Очередь даёт обход в ширину. Массив предков также отмечает посещённые вершины.
    while (!vertices.empty() && parent[sink] == -1)
    {
        int from = vertices.front();
        vertices.pop();

        for (int to = 0; to < vertexCount && parent[sink] == -1; ++to)
        {
            if (parent[to] == -1 && residual[from][to] > 0)
            {
                parent[to] = from;
                if (to != sink)
                    vertices.push(to);
            }
        }
    }

    return parent[sink] != -1;
}

/*
Пробный запуск для пути 1 → 2 → 3. После одного шага ожидается поток 3.

void TryOnePath()
{
    Graph graph;
    for (int i = 0; i < 3; ++i)
        graph.AddVertex();
    graph.SetCapacity(0, 1, 5);
    graph.SetCapacity(1, 2, 3);

    EdmondsKarp algorithm;
    FlowStep step;
    algorithm.Start(graph, 0, 2);
    algorithm.NextStep(step);
    // Здесь удобно поставить точку останова и посмотреть step.added.
}
*/
