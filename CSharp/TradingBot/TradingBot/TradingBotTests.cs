using System.Net;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;
using Moq;
using Moq.Protected;
using TradingBot.ApiClients;
using Xunit;

namespace TradingBot.Tests
{
    public class SchwabClientTests
    {
        [Fact]
        public async Task GetAccountsAsync_ReturnsExpectedJson()
        {
            // Arrange
            var expectedJson = "{\"accounts\":[{\"id\":\"123\"}]}";
            var handlerMock = new Mock<HttpMessageHandler>();
            handlerMock.Protected()
                .Setup<Task<HttpResponseMessage>>(
                    "SendAsync",
                    ItExpr.IsAny<HttpRequestMessage>(),
                    ItExpr.IsAny<CancellationToken>())
                .ReturnsAsync(new HttpResponseMessage
                {
                    StatusCode = HttpStatusCode.OK,
                    Content = new StringContent(expectedJson),
                });
            var httpClient = new HttpClient(handlerMock.Object);
            var client = new SchwabClient("dummy_token", httpClient);

            // Act
            var result = await client.GetAccountsAsync();

            // Assert
            Assert.Equal(expectedJson, result);
        }
    }

    public class TradingBotTests
    {
        [Fact]
        public void DummyTest_ShouldPass()
        {
            // Arrange
            int expected = 2;
            int actual = 1 + 1;

            // Act & Assert
            Assert.Equal(expected, actual);
        }
    }
}
