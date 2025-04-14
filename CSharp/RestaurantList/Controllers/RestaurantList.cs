using Microsoft.AspNetCore.Mvc;
using RestaurantList.Models;
using RestaurantList.Data;
using Microsoft.EntityFrameworkCore;

namespace RestaurantList.Controllers
{
    public class RestaurantList : Controller
    {
        private readonly RestaurantListContext _context;
        public RestaurantList(RestaurantListContext context)
        {
            _context = context;
        }

        public async Task<IActionResult> Index()
        {
            return View(await _context.Restaurants.ToListAsync());
        }
    }
}