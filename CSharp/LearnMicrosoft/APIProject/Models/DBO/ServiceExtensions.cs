using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;

namespace APIProject
{
    public static class ServiceExtensions
    {
        public static void AddDatabaseServices(this IServiceCollection services)
        {
            services.AddDbContext<Models.DBO.TodoDb>(options =>
                options.UseInMemoryDatabase("TodoList"));
        }
    }
}