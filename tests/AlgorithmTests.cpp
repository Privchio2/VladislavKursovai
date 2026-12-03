#include "Graph.h"
#include "EdmondsKarp.h"

#include <initializer_list>
#include <iostream>
#include <limits>
#include <stdexcept>

namespace
{
    struct Edge
    {
        int from;
        int to;
        int capacity;
    };

    void Check(bool condition, const char* message)
    {
        if (!condition)
            throw std::runtime_error(message);
    }

    // В примерах используются те же номера вершин, что и в окне программы.
    Graph MakeGraph(int vertexCount, std::initializer_list<Edge> edges)
    {
        Graph graph;
        for (int i = 0; i < vertexCount; ++i)
            Check(graph.AddVertex(), "could not add a vertex");

        for (const Edge& edge : edges)
            Check(graph.SetCapacity(edge.from - 1, edge.to - 1, edge.capacity),
                "could not set an edge capacity");

        return graph;
    }

    void CheckFlow(const Graph& graph, const EdmondsKarp& algorithm, int source, int sink)
    {
        for (int from = 0; from < graph.VertexCount(); ++from)
        {
            long long balance = 0;
            for (int to = 0; to < graph.VertexCount(); ++to)
            {
                int flow = algorithm.EdgeFlow(from, to);
                Check(flow >= 0 && flow <= graph.Capacity(from, to),
                    "edge flow is outside capacity bounds");
                balance += static_cast<long long>(flow) - algorithm.EdgeFlow(to, from);
            }

            if (from == source)
                Check(balance == algorithm.TotalFlow(), "wrong outgoing flow at the source");
            else if (from == sink)
                Check(balance == -algorithm.TotalFlow(), "wrong incoming flow at the sink");
            else
                Check(balance == 0, "flow conservation failed");
        }
    }

    FlowStep CheckStep(EdmondsKarp& algorithm, long long added, std::initializer_list<int> path)
    {
        FlowStep step{};
        Check(algorithm.NextStep(step), "expected an augmenting path");
        Check(step.added == added, "wrong increment");
        Check(step.length == static_cast<int>(path.size()), "wrong path length");

        int i = 0;
        for (int vertex : path)
            Check(step.vertices[i++] == vertex - 1, "wrong vertex in the BFS path");

        return step;
    }

    void CheckFinished(EdmondsKarp& algorithm, long long expected)
    {
        FlowStep step{};
        Check(!algorithm.NextStep(step), "unexpected extra augmenting path");
        Check(algorithm.IsFinished(), "algorithm did not complete");
        Check(algorithm.TotalFlow() == expected, "wrong maximum flow");
        Check(!algorithm.NextStep(step) && algorithm.TotalFlow() == expected,
            "completed algorithm changed on an extra call");
    }

    void TestSinglePath()
    {
        // Результат ограничивает ребро 2 → 3 с пропускной способностью 3.
        Graph graph = MakeGraph(3, { {1, 2, 8}, {2, 3, 3} });
        EdmondsKarp algorithm;
        Check(algorithm.Start(graph, 0, 2), "could not start");
        CheckStep(algorithm, 3, {1, 2, 3});
        CheckFlow(graph, algorithm, 0, 2);
        CheckFinished(algorithm, 3);

        algorithm.Reset();
        Check(algorithm.TotalFlow() == 0 && algorithm.EdgeFlow(0, 1) == 0,
            "flow survived reset");
        Check(algorithm.Start(graph, 0, 2), "could not restart");
        CheckStep(algorithm, 3, {1, 2, 3});
        CheckFinished(algorithm, 3);
    }

    void TestSharedEdge()
    {
        // Оба пути используют 1 → 2. Сумма 3 + 4 насыщает это ребро.
        Graph graph = MakeGraph(5, { {1, 2, 7}, {2, 3, 4}, {3, 5, 3}, {2, 4, 4}, {4, 5, 4} });
        EdmondsKarp algorithm;
        Check(algorithm.Start(graph, 0, 4), "could not start");
        CheckStep(algorithm, 3, {1, 2, 3, 5});
        CheckFlow(graph, algorithm, 0, 4);
        CheckStep(algorithm, 4, {1, 2, 4, 5});
        CheckFlow(graph, algorithm, 0, 4);
        Check(algorithm.EdgeFlow(0, 1) == 7, "shared edge was not saturated");
        CheckFinished(algorithm, 7);
    }

    void TestParallelRoutes()
    {
        // Пропускные способности трёх независимых маршрутов складываются: 3 + 4 + 6.
        Graph graph = MakeGraph(6,
            { {1, 2, 3}, {2, 6, 3}, {1, 3, 4}, {3, 6, 5}, {1, 4, 6}, {4, 5, 7}, {5, 6, 8} });
        EdmondsKarp algorithm;
        Check(algorithm.Start(graph, 0, 5), "could not start");
        CheckStep(algorithm, 3, {1, 2, 6});
        CheckStep(algorithm, 4, {1, 3, 6});
        CheckStep(algorithm, 6, {1, 4, 5, 6});
        CheckFinished(algorithm, 13);
        CheckFlow(graph, algorithm, 0, 5);
    }

    void TestNoPath()
    {
        Graph graph = MakeGraph(4, { {1, 2, 7}, {3, 2, 4}, {3, 4, 5} });
        EdmondsKarp algorithm;
        Check(algorithm.Start(graph, 0, 3), "could not start");
        CheckFinished(algorithm, 0);
        CheckFlow(graph, algorithm, 0, 3);
    }

    void TestReverseResidualEdge()
    {
        // Второй путь проходит по остатку 4 → 2 и снимает поток с ребра 2 → 4.
        Graph graph = MakeGraph(6,
            { {1, 2, 1}, {1, 3, 1}, {2, 4, 1}, {2, 5, 1}, {3, 4, 1}, {4, 6, 1}, {5, 6, 1} });
        EdmondsKarp algorithm;
        Check(algorithm.Start(graph, 0, 5), "could not start");
        CheckStep(algorithm, 1, {1, 2, 4, 6});
        CheckFlow(graph, algorithm, 0, 5);
        Check(algorithm.EdgeFlow(1, 3) == 1, "first path did not use 2 -> 4");
        FlowStep step = CheckStep(algorithm, 1, {1, 3, 4, 2, 5, 6});
        Check(step.canceled[2] == 1 && algorithm.EdgeFlow(1, 3) == 0,
            "second path did not cancel 2 -> 4");
        CheckFinished(algorithm, 2);
        CheckFlow(graph, algorithm, 0, 5);
    }

    void TestOppositeEdges()
    {
        // На втором шаге участок 4 → 2 снимает 1 с обратного ребра
        // и добавляет оставшиеся 2 на собственное ребро.
        Graph graph = MakeGraph(6, { {1, 2, 1}, {1, 3, 3}, {2, 4, 1}, {4, 2, 2},
            {2, 5, 3}, {3, 4, 3}, {4, 6, 1}, {5, 6, 3} });
        EdmondsKarp algorithm;
        Check(algorithm.Start(graph, 0, 5), "could not start");
        CheckStep(algorithm, 1, {1, 2, 4, 6});
        CheckFlow(graph, algorithm, 0, 5);
        FlowStep step = CheckStep(algorithm, 3, {1, 3, 4, 2, 5, 6});
        Check(step.canceled[2] == 1 && algorithm.EdgeFlow(1, 3) == 0
            && algorithm.EdgeFlow(3, 1) == 2, "wrong split on opposite edges");
        CheckFinished(algorithm, 4);
        CheckFlow(graph, algorithm, 0, 5);
    }

    void TestInvalidInput()
    {
        Graph empty;
        EdmondsKarp algorithm;
        Check(!algorithm.Start(empty, 0, 1), "accepted empty graph");

        Graph graph = MakeGraph(3, { {2, 1, 5} });
        Check(!graph.SetCapacity(1, 0, -3), "accepted negative capacity");
        Check(!graph.SetCapacity(1, 1, 1), "accepted a loop");
        Check(!graph.SetCapacity(-1, 0, 1), "accepted negative index");
        Check(!graph.SetCapacity(1, 3, 1), "accepted out-of-range index");
        Check(graph.Capacity(1, 0) == 5, "invalid edit changed a valid capacity");
        Check(!algorithm.Start(graph, 1, 1), "accepted equal source and sink");
        Check(!algorithm.Start(graph, -1, 0), "accepted invalid source");
        Check(!algorithm.Start(graph, 1, 3), "accepted invalid sink");
        Check(algorithm.Start(graph, 1, 0), "could not start with source 2 and sink 1");
        CheckStep(algorithm, 5, {2, 1});
        CheckFinished(algorithm, 5);
        Check(graph.SetCapacity(1, 0, 0), "could not remove edge");
        Check(algorithm.Start(graph, 1, 0), "could not restart after edit");
        CheckFinished(algorithm, 0);
    }

    void TestVertexLimit()
    {
        Graph graph = MakeGraph(20, {});
        Check(Graph::MaxVertices == 20 && graph.VertexCount() == 20, "wrong vertex limit");
        Check(!graph.AddVertex() && graph.VertexCount() == 20, "accepted a 21st vertex");

        for (int from = 0; from < 19; ++from)
            Check(graph.SetCapacity(from, from + 1, 9), "could not add chain edge");

        EdmondsKarp algorithm;
        Check(algorithm.Start(graph, 0, 19), "could not start");
        FlowStep step = CheckStep(algorithm, 9, {1, 2, 3, 4, 5, 6, 7, 8, 9, 10,
            11, 12, 13, 14, 15, 16, 17, 18, 19, 20});
        Check(step.canceled[18] == 0, "chain unexpectedly used a reverse edge");
        CheckFinished(algorithm, 9);
        CheckFlow(graph, algorithm, 0, 19);
        graph.Clear();
        Check(graph.VertexCount() == 0, "graph was not cleared");
        Check(graph.AddVertex() && graph.AddVertex() && graph.Capacity(0, 1) == 0,
            "a cleared capacity survived");
    }

    void TestLargeCapacity()
    {
        // Остаток 4 → 2 и общий поток достигают удвоенного максимума int.
        const int cap = std::numeric_limits<int>::max();
        Graph graph = MakeGraph(6, { {1, 2, cap}, {1, 3, cap}, {2, 4, cap}, {4, 2, cap},
            {2, 5, cap}, {3, 4, cap}, {4, 6, cap}, {5, 6, cap} });
        EdmondsKarp algorithm;
        Check(algorithm.Start(graph, 0, 5), "could not start");
        CheckStep(algorithm, cap, {1, 2, 4, 6});
        FlowStep step = CheckStep(algorithm, cap, {1, 3, 4, 2, 5, 6});
        Check(step.canceled[2] == cap, "wrong cancellation at maximum capacity");
        CheckFinished(algorithm, 2LL * cap);
        CheckFlow(graph, algorithm, 0, 5);
    }
}

int main()
{
    struct Test
    {
        const char* name;
        void (*run)();
    };
    const Test tests[] = {
        {"single path (3)", TestSinglePath},
        {"augmenting paths with a shared edge (7)", TestSharedEdge},
        {"parallel routes (13)", TestParallelRoutes},
        {"no path (0)", TestNoPath},
        {"reverse residual edge (2)", TestReverseResidualEdge},
        {"opposite edges (4)", TestOppositeEdges},
        {"invalid input", TestInvalidInput},
        {"20 vertices (9)", TestVertexLimit},
        {"large capacities (4294967294)", TestLargeCapacity}
    };

    int failures = 0;
    for (const Test& test : tests)
    {
        try
        {
            test.run();
            std::cout << "[OK] " << test.name << '\n';
        }
        catch (const std::exception& error)
        {
            ++failures;
            std::cerr << "[FAIL] " << test.name << ": " << error.what() << '\n';
        }
    }

    std::cout << (sizeof(tests) / sizeof(tests[0]) - failures) << "/"
              << sizeof(tests) / sizeof(tests[0]) << " passed\n";
    return failures == 0 ? 0 : 1;
}
